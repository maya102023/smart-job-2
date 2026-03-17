from flask import Blueprint, render_template, request, redirect, url_for, flash, session, current_app
from werkzeug.security import generate_password_hash
from werkzeug.utils import secure_filename
from datetime import datetime
from random import randint
import os
import uuid
from app import db
from app.models.user import User
from app.models.job_seeker import JobSeeker
from app.models.JobSeekerSkills import JobSeekerSkill
from app.models.JobSeekerExperience import JobSeekerExperience
from app.models.JobSeekerEducation import JobSeekerEducation
from app.models.JobSeekerProjects import JobSeekerProject
from app.models.application import Application
from app.models.job import Job
from app.models.recruiter import Recruiter
from app.models.company import Company
from app.models.notification import Notification
from app.services.cv_parser import parse_cv
from app.services.ai_matching import generate_match_notifications

jobseeker_bp = Blueprint(
    "jobseeker",
    __name__,
    template_folder="../templates",
    url_prefix="/jobseeker"
)

# ------------------- Helpers -------------------
def _get_cv_upload_folder() -> str:
    upload_root = current_app.config.get("CV_UPLOAD_FOLDER") or os.path.join(
        current_app.root_path, "uploads"
    )
    os.makedirs(upload_root, exist_ok=True)
    return upload_root

def _get_current_job_seeker():
    user_id = session.get("user_id")
    user_role = session.get("role")
    if not user_id or user_role != "job_seeker":
        return None
    return JobSeeker.query.filter_by(user_id=user_id).first()

@jobseeker_bp.route("/signup", methods=["GET", "POST"])
def signup_job_seeker():
    if request.method == "POST":
        full_name = request.form.get("full_name")
        email = request.form.get("email")
        password = request.form.get("password")
        phone_number = request.form.get("phone_number")
        skills = request.form.get("skills")
        experience_years = request.form.get("experience_years")
        location = request.form.get("location")
        cv_file = request.files.get("cv_file")

        if not full_name or not email or not password:
            flash("Full name, email and password are required.", "error")
            return render_template("accounts/signup_jobseeker.html")

        if User.query.filter_by(email=email, role="job_seeker").first():
            flash("An account with this email already exists for a job seeker.", "error")
            return render_template("accounts/signup_jobseeker.html")

        verification_code = f"{randint(100000, 999999)}"

        temp_cv_path = None
        parsed = {}
        cv_text = ""

        if cv_file and cv_file.filename:
            upload_root = _get_cv_upload_folder()
            safe_name = secure_filename(cv_file.filename)
            temp_name = f"pending_{uuid.uuid4().hex}_{safe_name}"
            temp_cv_path = os.path.join(upload_root, temp_name)

            # Save the file temporarily
            cv_file.save(temp_cv_path)

            # Extract text based on file type
            if cv_file.filename.lower().endswith(".pdf"):
                import pdfplumber
                with pdfplumber.open(temp_cv_path) as pdf:
                    cv_text = "\n".join(page.extract_text() for page in pdf.pages if page.extract_text())
            elif cv_file.filename.lower().endswith((".doc", ".docx")):
                import docx
                doc = docx.Document(temp_cv_path)
                cv_text = "\n".join([p.text for p in doc.paragraphs])
            else:
                # fallback: assume plain text
                with open(temp_cv_path, "r", encoding="utf-8", errors="ignore") as f:
                    cv_text = f.read()

            # Parse the CV text
            parsed = parse_cv(cv_text)

        # Store only JSON-serializable info in session
        session["pending_jobseeker_signup"] = {
            "full_name": full_name,
            "email": email,
            "password_hash": generate_password_hash(password),
            "phone_number": phone_number,
            "skills": skills,
            "experience_years": experience_years,
            "location": location,
            "cv_filename": cv_file.filename if cv_file else None,
            "temp_cv_path": temp_cv_path,  # just the path string
            "parsed_cv": parsed
        }
        session["pending_jobseeker_code"] = verification_code

        flash(f"Your verification code is {verification_code}.", "info")
        return redirect(url_for("jobseeker.verify_signup"))

    return render_template("accounts/signup_jobseeker.html")
@jobseeker_bp.route("/signup/verify", methods=["GET", "POST"])
def verify_signup():
    pending = session.get("pending_jobseeker_signup")
    expected_code = session.get("pending_jobseeker_code")

    if not pending or not expected_code:
        flash("Your signup session has expired. Please start again.", "error")
        return redirect(url_for("jobseeker.signup_job_seeker"))

    if request.method == "POST":
        submitted_code = request.form.get("verification_code")
        if not submitted_code or submitted_code != expected_code:
            flash("Invalid verification code. Please try again.", "error")
            return render_template("accounts/verify_jobseeker.html")

        try:
            # Create User
            user = User(
                email=pending["email"],
                password_hash=pending["password_hash"],
                role="job_seeker",
            )
            db.session.add(user)
            db.session.commit()

            # Create JobSeeker
            job_seeker = JobSeeker(
                full_name=pending.get("full_name"),
                phone_number=pending.get("phone_number"),
                skills=pending.get("skills"),
                experience_years=pending.get("experience_years"),
                location=pending.get("location"),
                user_id=user.user_id,
            )
            db.session.add(job_seeker)
            db.session.commit()

            # Move CV file to final path
            temp_cv_path = pending.get("temp_cv_path")
            if temp_cv_path:
                upload_root = _get_cv_upload_folder()
                _, ext = os.path.splitext(temp_cv_path)
                final_name = f"{job_seeker.job_seeker_id}{ext or ''}"
                final_path = os.path.join(upload_root, final_name)
                os.replace(temp_cv_path, final_path)
                job_seeker.cv_file_path = os.path.relpath(final_path, current_app.root_path)

            db.session.commit()

            # Save parsed CV safely
            parsed = pending.get("parsed_cv", {})

            # Skills
            for name in parsed.get("skills", []):
                db.session.add(JobSeekerSkill(job_seeker_id=job_seeker.job_seeker_id, skill_name=name))

            # Experience
            for exp in parsed.get("experience", []):
                if isinstance(exp, str):
                    exp = {"job_title": exp, "company_name": "", "description": ""}
                db.session.add(JobSeekerExperience(
                    job_seeker_id=job_seeker.job_seeker_id,
                    job_title=exp.get("job_title") or "Experience",
                    company_name=exp.get("company_name") or "",
                    description=exp.get("description") or "",
                ))

            # Education
            for edu in parsed.get("education", []):
                if isinstance(edu, str):
                    edu = {"institution_name": edu, "degree": "", "field_of_study": "", "description": ""}
                db.session.add(JobSeekerEducation(
                    job_seeker_id=job_seeker.job_seeker_id,
                    institution_name=edu.get("institution_name") or "Education",
                    degree=edu.get("degree") or "",
                    field_of_study=edu.get("field_of_study") or "",
                    description=edu.get("description") or "",
                ))

            # Projects
            for proj in parsed.get("projects", []):
                if isinstance(proj, str):
                    proj = {"title": proj, "description": "", "technologies": ""}
                db.session.add(JobSeekerProject(
                    job_seeker_id=job_seeker.job_seeker_id,
                    title=proj.get("title") or "Project",
                    description=proj.get("description") or "",
                    technologies=proj.get("technologies") or "",
                ))

            job_seeker.last_ai_run = datetime.utcnow()
            db.session.commit()

            # Clean session
            session.pop("pending_jobseeker_signup", None)
            session.pop("pending_jobseeker_code", None)

            flash("Job seeker account created successfully! You can now log in.", "success")
            return redirect(url_for("auth.login"))

        except Exception as e:
            db.session.rollback()
            flash(f"Error completing signup: {str(e)}", "error")
            return render_template("accounts/verify_jobseeker.html")

    return render_template("accounts/verify_jobseeker.html")
# ------------------- DASHBOARD -------------------
@jobseeker_bp.route("/dashboard")
def dashboard():
    job_seeker = _get_current_job_seeker()
    if not job_seeker:
        flash("Please log in to view your dashboard.", "error")
        return redirect(url_for("auth.login"))

    query = (
        db.session.query(Application, Job, Recruiter, Company)
        .join(Job, Application.job_id == Job.job_id)
        .join(Recruiter, Job.recruiter_id == Recruiter.recruiter_id)
        .outerjoin(Company, Recruiter.company_id == Company.company_id)
        .filter(Application.job_seeker_id == job_seeker.job_seeker_id)
    )

    rows = query.all()
    applications = []
    for application, job, recruiter, company in rows:
        applications.append({
            "application_id": application.application_id,
            "status": application.status,
            "applied_at": application.applied_at,
            "job": {
                "job_id": job.job_id,
                "title": job.title,
                "location": job.location,
                "salary_range": job.salary_range,
                "job_type": str(job.job_type) if job.job_type else None,
                "employer": {
                    "company_name": company.name if company else recruiter.full_name
                },
            },
        })

    total_applications = len(applications)
    pending_applications = sum(1 for a in applications if a["status"] == "pending")
    accepted_applications = sum(1 for a in applications if a["status"] == "accepted")

    notifications = (
        Notification.query.filter_by(job_seeker_id=job_seeker.job_seeker_id)
        .order_by(Notification.created_at.desc())
        .limit(10)
        .all()
    )

    return render_template(
        "dashboard/dashboard_jobseeker.html",
        applications=applications,
        total_applications=total_applications,
        pending_applications=pending_applications,
        accepted_applications=accepted_applications,
        notifications=notifications,
        job_seeker=job_seeker,
    )


# ------------------- PROFILE -------------------
@jobseeker_bp.route("/profile", methods=["GET", "POST"])
def profile():
    job_seeker = _get_current_job_seeker()
    if not job_seeker:
        flash("Please log in to view your profile.", "error")
        return redirect(url_for("auth.login"))

    if request.method == "POST":
        job_seeker.full_name = request.form.get("full_name", job_seeker.full_name)
        job_seeker.phone_number = request.form.get("phone_number", job_seeker.phone_number)
        job_seeker.location = request.form.get("location", job_seeker.location)
        job_seeker.preferences = request.form.get("preferences", job_seeker.preferences)
        job_seeker.notifications_enabled = bool(request.form.get("notifications_enabled"))
        db.session.commit()
        flash("Profile updated successfully.", "success")
        return redirect(url_for("jobseeker.profile"))

    skills = JobSeekerSkill.query.filter_by(job_seeker_id=job_seeker.job_seeker_id).all()
    experiences = JobSeekerExperience.query.filter_by(job_seeker_id=job_seeker.job_seeker_id).all()
    education_entries = JobSeekerEducation.query.filter_by(job_seeker_id=job_seeker.job_seeker_id).all()
    projects = JobSeekerProject.query.filter_by(job_seeker_id=job_seeker.job_seeker_id).all()

    return render_template(
        "dashboard/jobseeker_profile.html",
        job_seeker=job_seeker,
        skills=skills,
        experiences=experiences,
        education_entries=education_entries,
        projects=projects,
    )


@jobseeker_bp.route("/profile/upload-cv", methods=["POST"])
def upload_cv():
    job_seeker = _get_current_job_seeker()
    if not job_seeker:
        flash("Please log in to upload your CV.", "error")
        return redirect(url_for("auth.login"))

    file = request.files.get("cv_file")
    if not file or file.filename == "":
        flash("Please choose a CV file to upload.", "error")
        return redirect(url_for("jobseeker.profile"))

    # 1. Save the file to uploads folder
    upload_root = r"C:\Users\Lenovo\Downloads\smart-job-platform2\app\uploads"
    os.makedirs(upload_root, exist_ok=True)
    safe_name = secure_filename(file.filename)
    _, ext = os.path.splitext(safe_name)
    final_name = f"{job_seeker.job_seeker_id}{ext or ''}"
    final_path = os.path.join(upload_root, final_name)
    file.save(final_path)

    # Update job seeker CV path
    job_seeker.cv_file_path = os.path.relpath(final_path, current_app.root_path)

    # 2. Extract text from file
    cv_text = ""
    if ext.lower() == ".pdf":
        import pdfplumber
        with pdfplumber.open(final_path) as pdf:
            cv_text = "\n".join(
                page.extract_text() for page in pdf.pages if page.extract_text()
            )
    elif ext.lower() in (".doc", ".docx"):
        import docx
        doc = docx.Document(final_path)
        cv_text = "\n".join([p.text for p in doc.paragraphs])
    else:
        # fallback to plain text
        with open(final_path, "r", encoding="utf-8", errors="ignore") as f:
            cv_text = f.read()

    # 3. Parse the text
    parsed = parse_cv(cv_text)

    # 4. Clear old entries
    JobSeekerSkill.query.filter_by(job_seeker_id=job_seeker.job_seeker_id).delete()
    JobSeekerExperience.query.filter_by(job_seeker_id=job_seeker.job_seeker_id).delete()
    JobSeekerEducation.query.filter_by(job_seeker_id=job_seeker.job_seeker_id).delete()
    JobSeekerProject.query.filter_by(job_seeker_id=job_seeker.job_seeker_id).delete()

    # 5. Save parsed info
    for name in parsed.get("skills", []):
        db.session.add(JobSeekerSkill(job_seeker_id=job_seeker.job_seeker_id, skill_name=name))

    for exp in parsed.get("experience", []):
        db.session.add(JobSeekerExperience(
            job_seeker_id=job_seeker.job_seeker_id,
            job_title=exp.get("job_title") or "Experience",
            company_name=exp.get("company_name") or "",
            description=exp.get("description") or "",
        ))

    for edu in parsed.get("education", []):
        db.session.add(JobSeekerEducation(
            job_seeker_id=job_seeker.job_seeker_id,
            institution_name=edu.get("institution_name") or "Education",
            degree=edu.get("degree") or "",
            field_of_study=edu.get("field_of_study") or "",
            description=edu.get("description") or "",
        ))

    for proj in parsed.get("projects", []):
        db.session.add(JobSeekerProject(
            job_seeker_id=job_seeker.job_seeker_id,
            title=proj.get("title") or "Project",
            description=proj.get("description") or "",
            technologies=proj.get("technologies") or "",
        ))

    job_seeker.last_ai_run = datetime.utcnow()
    db.session.commit()

    flash("CV uploaded and parsed successfully.", "success")
    return redirect(url_for("jobseeker.profile"))


# ------------------- JOB MATCHES -------------------
@jobseeker_bp.route("/matches/run", methods=["POST"])
def run_matches():
    job_seeker = _get_current_job_seeker()
    if not job_seeker:
        flash("Please log in to get job matches.", "error")
        return redirect(url_for("auth.login"))

    created_notifications = generate_match_notifications(job_seeker)
    flash(f"Found {len(created_notifications)} new job matches." if created_notifications else "No new job matches found.", "info")
    return redirect(url_for("jobseeker.dashboard"))


# ------------------- NOTIFICATIONS -------------------
@jobseeker_bp.route("/notifications/<notification_id>/respond", methods=["POST"])
def respond_to_notification(notification_id):
    job_seeker = _get_current_job_seeker()
    if not job_seeker:
        flash("Please log in to respond to notifications.", "error")
        return redirect(url_for("auth.login"))

    notification = Notification.query.filter_by(
        notification_id=notification_id, job_seeker_id=job_seeker.job_seeker_id
    ).first_or_404()

    response = request.form.get("response")
    if response not in ("yes", "no"):
        flash("Invalid response. Please choose Yes or No.", "error")
        return redirect(url_for("jobseeker.dashboard"))

    notification.job_seeker_response = response
    notification.responded_at = datetime.utcnow()
    notification.is_read = True
    db.session.commit()

    flash("Your response has been recorded.", "success")
    return redirect(url_for("jobseeker.dashboard"))


# ------------------- OTHER -------------------
@jobseeker_bp.route("/signup/choice", methods=["GET"])
def signup_choice():
    return render_template("accounts/signup_choice.html")

@jobseeker_bp.route("/login")
def legacy_login_redirect():
    return redirect(url_for("auth.login"))