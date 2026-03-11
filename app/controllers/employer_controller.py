from flask import Blueprint, render_template, request, redirect, url_for, flash, session, abort
from werkzeug.security import generate_password_hash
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
        phone_number = request.form.get("phone_number")
        position_title = request.form.get("position_title")
        password1 = request.form.get("password1")
        password2 = request.form.get("password2")


        # Password validation
        if password1 != password2:
            flash("Passwords do not match.", "error")
            return render_template("accounts/signup_employer.html")

        # Check if email already exists
        if User.query.filter_by(email=email).first():
            flash("Email already exists.", "error")
            return render_template("accounts/signup_employer.html")

        

        try:
            # Create user
            user = User(
                email=email,
                password_hash=generate_password_hash(password1),
                role="recruiter"
            )
            db.session.add(user)
            db.session.commit()  # to get user_id

            

            # Create recruiter profile
            recruiter = Recruiter(
                full_name=full_name,
                phone_number=phone_number,
                position_title=position_title,
                user_id=user.user_id,
            company_id=None  # link only if company exists company_id=company.company_id
            )
            db.session.add(recruiter)
            db.session.commit()

            flash("Employer account created successfully!", "success")
            return redirect(url_for("auth.login"))

        except Exception as e:
            db.session.rollback()
            flash(f"Error creating account: {str(e)}", "error")
            return render_template("accounts/signup_employer.html")

    return render_template("accounts/signup_employer.html")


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