from flask import Blueprint, render_template, request, redirect, url_for, flash, session, abort
from werkzeug.security import generate_password_hash
from random import randint
from .. import db
from ..models.user import User
from ..models.company import Company
from ..models.recruiter import Recruiter
from ..models.application import Application
from ..models.notification import Notification

# Blueprint for employer, URL prefix /employer
employer_bp = Blueprint(
    "employer",
    __name__,
    template_folder="../templates",
    url_prefix="/employer"
)

@employer_bp.route("/signup", methods=["GET", "POST"])
def signup_employer():
    if request.method == "POST":
        full_name = request.form.get("full_name")
        email = request.form.get("email")
        country_code = request.form.get("country_code")
        local_phone = request.form.get("phone_number")
        position_title = request.form.get("position_title")
        password = request.form.get("password")

        # Combine phone with country code in a professional E.164‑like format
        phone_number = None
        if country_code and local_phone:
            phone_number = f"{country_code}{local_phone}".replace(" ", "")

        # Basic validation
        if not full_name or not email or not password:
            flash("Full name, email and password are required.", "error")
            return render_template("accounts/signup_employer.html")

        # Check if email already exists for the recruiter role
        if User.query.filter_by(email=email, role="recruiter").first():
            flash("An employer account with this email already exists.", "error")
            return render_template("accounts/signup_employer.html")

        # Prepare pending signup with verification code
        verification_code = f"{randint(100000, 999999)}"
        session["pending_employer_signup"] = {
            "full_name": full_name,
            "email": email,
            "password_hash": generate_password_hash(password),
            "phone_number": phone_number,
            "position_title": position_title,
        }
        session["pending_employer_code"] = verification_code

        # On-screen verification code (no email sending).
        flash(
            "Verification code generated. Copy it and enter it on the next page.",
            "success",
        )
        flash(f"Your verification code is {verification_code}.", "info")

        return redirect(url_for("employer.verify_signup"))

    return render_template("accounts/signup_employer.html")


@employer_bp.route("/signup/verify", methods=["GET", "POST"])
def verify_signup():
    pending = session.get("pending_employer_signup")
    expected_code = session.get("pending_employer_code")

    if not pending or not expected_code:
        flash("Your signup session has expired. Please start again.", "error")
        return redirect(url_for("employer.signup_employer"))

    if request.method == "POST":
        submitted_code = request.form.get("verification_code")
        if not submitted_code or submitted_code != expected_code:
            flash("Invalid verification code. Please try again.", "error")
            return render_template("accounts/verify_employer.html")

        try:
            # Create user
            user = User(
                email=pending["email"],
                password_hash=pending["password_hash"],
                role="recruiter",
            )
            db.session.add(user)
            db.session.commit()  # to get user_id

            # Create recruiter profile
            recruiter = Recruiter(
                full_name=pending.get("full_name"),
                phone_number=pending.get("phone_number"),
                position_title=pending.get("position_title"),
                user_id=user.user_id,
                company_id=None,
            )
            db.session.add(recruiter)
            db.session.commit()

            flash("Employer account created successfully!", "success")

            # Clear session state
            session.pop("pending_employer_signup", None)
            session.pop("pending_employer_code", None)

            return redirect(url_for("auth.login"))

        except Exception as e:
            db.session.rollback()
            flash(f"Error completing signup: {str(e)}", "error")
            return render_template("accounts/verify_employer.html")

    return render_template("accounts/verify_employer.html")


def _get_current_recruiter():
    user_id = session.get("user_id")
    role = session.get("role")
    if not user_id or role != "recruiter":
        return None
    return Recruiter.query.filter_by(user_id=user_id).first()


@employer_bp.route("/applications/<application_id>/status", methods=["POST"])
def update_application_status(application_id):
    """
    Allow recruiters to update an application's status.
    Only 'accepted' or 'rejected' are allowed – no pending.
    """
    recruiter = _get_current_recruiter()
    if not recruiter:
        flash("Please log in as a recruiter to manage applications.", "error")
        return redirect(url_for("auth.login"))

    application = Application.query.filter_by(application_id=application_id).first_or_404()

    # In a fuller implementation we would also ensure the job for this
    # application belongs to the current recruiter.

    new_status = request.form.get("status")
    if new_status not in ("accepted", "rejected"):
        abort(400, description="Invalid status. Must be 'accepted' or 'rejected'.")

    application.status = new_status
    db.session.commit()

    # Notify the job seeker about the decision
    notification = Notification(
        job_seeker_id=application.job_seeker_id,
        job_id=application.job_id,
        application_id=application.application_id,
        message=f"Your application status has been updated to {new_status}.",
        notification_type="application_status",
        action_link=None,
    )
    db.session.add(notification)
    db.session.commit()

    flash("Application status updated.", "success")
    return redirect(request.referrer or url_for("employer.dashboard"))


@employer_bp.route("/dashboard")
def dashboard():
    """
    Simple recruiter dashboard shell. Can be extended to show jobs and applications.
    """
    recruiter = _get_current_recruiter()
    if not recruiter:
        flash("Please log in as an employer to view your dashboard.", "error")
        return redirect(url_for("auth.login"))

    return render_template("dashboard/dashboard_recruiter.html")