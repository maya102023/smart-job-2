from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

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

# Blueprint with URL prefix so route becomes /jobseeker/signup
jobseeker_bp = Blueprint(
    "jobseeker",
    __name__,
    template_folder="../templates",  # adjust if needed
    url_prefix="/jobseeker"
)


def _get_current_job_seeker():
    """
    Helper to resolve the currently logged-in job seeker from the session.
    Returns None if not authenticated as a job seeker.
    """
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

        # Basic validation
        if not full_name or not email or not password:
            flash("Full name, email and password are required.", "error")
            return render_template("accounts/signup_jobseeker.html")

        if User.query.filter_by(email=email).first():
            flash("Email already exists.", "error")
            return render_template("accounts/signup_jobseeker.html")

        # Hash the password
        hashed_password = generate_password_hash(password)

        # Create User
        user = User(email=email, password_hash=hashed_password, role="job_seeker")
        db.session.add(user)
        db.session.commit()  # commit to get user_id

        # Create JobSeeker profile
        job_seeker = JobSeeker(
            full_name=full_name,
            phone_number=phone_number,
            skills=skills,
            experience_years=experience_years,
            location=location,
            user_id=user.user_id,
        )
        db.session.add(job_seeker)
        db.session.commit()

        # If a CV was uploaded during signup, parse it and
        # auto-fill the structured tables for this job seeker.
        if cv_file and cv_file.filename:
            job_seeker.cv_file_path = cv_file.filename

            parsed = parse_cv(cv_file)

            # Clear any existing structured data (should be empty on signup)
            JobSeekerSkill.query.filter_by(job_seeker_id=job_seeker.job_seeker_id).delete()
            JobSeekerExperience.query.filter_by(job_seeker_id=job_seeker.job_seeker_id).delete()
            JobSeekerEducation.query.filter_by(job_seeker_id=job_seeker.job_seeker_id).delete()
            JobSeekerProject.query.filter_by(job_seeker_id=job_seeker.job_seeker_id).delete()

            for name in parsed.get("skills", []):
                db.session.add(
                    JobSeekerSkill(
                        job_seeker_id=job_seeker.job_seeker_id,
                        skill_name=name,
                        proficiency_level="",
                    )
                )

            for exp in parsed.get("experience", []):
                db.session.add(
                    JobSeekerExperience(
                        job_seeker_id=job_seeker.job_seeker_id,
                        job_title=exp.get("job_title") or "Experience",
                        company_name=exp.get("company_name") or "",
                        description=exp.get("description") or "",
                    )
                )

            for edu in parsed.get("education", []):
                db.session.add(
                    JobSeekerEducation(
                        job_seeker_id=job_seeker.job_seeker_id,
                        institution_name=edu.get("institution_name") or "Education",
                        degree=edu.get("degree") or "",
                        field_of_study=edu.get("field_of_study") or "",
                        description=edu.get("description") or "",
                    )
                )

            for proj in parsed.get("projects", []):
                db.session.add(
                    JobSeekerProject(
                        job_seeker_id=job_seeker.job_seeker_id,
                        title=proj.get("title") or "Project",
                        description=proj.get("description") or "",
                        technologies=proj.get("technologies") or "",
                    )
                )

            job_seeker.last_ai_run = datetime.utcnow()
            db.session.commit()

        flash("Job seeker account created successfully! You can now log in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("accounts/signup_jobseeker.html")


@jobseeker_bp.route("/dashboard")
def dashboard():
    job_seeker = _get_current_job_seeker()
    if not job_seeker:
        flash("Please log in to view your dashboard.", "error")
        return redirect(url_for("auth.login"))

    # Applications joined with jobs and companies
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
        applications.append(
            {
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
            }
        )

    total_applications = len(applications)
    pending_applications = sum(1 for a in applications if a["status"] == "pending")
    accepted_applications = sum(1 for a in applications if a["status"] == "accepted")

    # Recent notifications for the job seeker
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


@jobseeker_bp.route("/profile", methods=["GET", "POST"])
def profile():
    job_seeker = _get_current_job_seeker()
    if not job_seeker:
        flash("Please log in to view your profile.", "error")
        return redirect(url_for("auth.login"))

    if request.method == "POST":
        # Allow updating basic profile details, but not any recruiter-owned data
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

    # For now we store only the filename; file storage backend can be extended later.
    job_seeker.cv_file_path = file.filename

    parsed = parse_cv(file)

    # Clear previous structured data before refilling from this CV
    JobSeekerSkill.query.filter_by(job_seeker_id=job_seeker.job_seeker_id).delete()
    JobSeekerExperience.query.filter_by(job_seeker_id=job_seeker.job_seeker_id).delete()
    JobSeekerEducation.query.filter_by(job_seeker_id=job_seeker.job_seeker_id).delete()
    JobSeekerProject.query.filter_by(job_seeker_id=job_seeker.job_seeker_id).delete()

    for name in parsed.get("skills", []):
        db.session.add(
            JobSeekerSkill(
                job_seeker_id=job_seeker.job_seeker_id,
                skill_name=name,
                proficiency_level="",
            )
        )

    for exp in parsed.get("experience", []):
        db.session.add(
            JobSeekerExperience(
                job_seeker_id=job_seeker.job_seeker_id,
                job_title=exp.get("job_title") or "Experience",
                company_name=exp.get("company_name") or "",
                description=exp.get("description") or "",
            )
        )

    for edu in parsed.get("education", []):
        db.session.add(
            JobSeekerEducation(
                job_seeker_id=job_seeker.job_seeker_id,
                institution_name=edu.get("institution_name") or "Education",
                degree=edu.get("degree") or "",
                field_of_study=edu.get("field_of_study") or "",
                description=edu.get("description") or "",
            )
        )

    for proj in parsed.get("projects", []):
        db.session.add(
            JobSeekerProject(
                job_seeker_id=job_seeker.job_seeker_id,
                title=proj.get("title") or "Project",
                description=proj.get("description") or "",
                technologies=proj.get("technologies") or "",
            )
        )

    job_seeker.last_ai_run = datetime.utcnow()
    db.session.commit()

    flash("CV uploaded and profile auto-filled successfully.", "success")
    return redirect(url_for("jobseeker.profile"))


@jobseeker_bp.route("/matches/run", methods=["POST"])
def run_matches():
    job_seeker = _get_current_job_seeker()
    if not job_seeker:
        flash("Please log in to get job matches.", "error")
        return redirect(url_for("auth.login"))

    created_notifications = generate_match_notifications(job_seeker)
    if created_notifications:
        flash(f"Found {len(created_notifications)} new job matches.", "success")
    else:
        flash("No new job matches found right now.", "info")

    return redirect(url_for("jobseeker.dashboard"))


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
@jobseeker_bp.route("/signup/choice", methods=["GET"])
def signup_choice():
    return render_template("accounts/signup_choice.html")


@jobseeker_bp.route("/login")
def legacy_login_redirect():
    """
    Backwards-compatible route so older links to /jobseeker/login
    keep working. Delegates to the unified auth login page.
    """
    return redirect(url_for("auth.login"))