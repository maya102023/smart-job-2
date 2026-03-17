from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from werkzeug.security import check_password_hash

from app.models.user import User

# Blueprint for auth/signup pages
auth_bp = Blueprint("auth", __name__, template_folder="../templates", url_prefix="")


@auth_bp.route("/signup")
def signup_choice():
    """
    Simple signup choice page that links to the dedicated
    job seeker and employer signup routes.
    """
    return render_template("accounts/signup.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """
    Unified login for both Job Seekers and Employers.
    Uses the User model and redirects to the appropriate dashboard
    based on role after successful authentication.
    """
    if request.method == "POST":
        user_type = request.form.get("user_type")  # job_seeker or employer
        username_or_email = request.form.get("username_or_email")
        password = request.form.get("password")

        if not username_or_email or not password or user_type not in ("job_seeker", "employer"):
            flash("Please fill in all required fields.", "error")
            return render_template("accounts/login.html")

        # Map UI user_type to internal role
        expected_role = "job_seeker" if user_type == "job_seeker" else "recruiter"

        user = User.query.filter_by(email=username_or_email, role=expected_role).first()
        if not user or not check_password_hash(user.password_hash, password):
            flash("Invalid credentials. Please check your email, password, and user type.", "error")
            return render_template("accounts/login.html")

        # Persist session
        session["user_id"] = user.user_id
        session["role"] = user.role

        # Redirect based on role
        if user.role == "job_seeker":
            return redirect(url_for("jobseeker.dashboard"))
        if user.role == "recruiter":
            return redirect(url_for("employer.dashboard"))

        # Fallback (admin or other roles)
        flash("Logged in successfully.", "success")
        return redirect(url_for("auth.signup_choice"))

    return render_template("accounts/login.html")


@auth_bp.route("/login/google")
def google_login():
    """
    Placeholder endpoint for Google OAuth sign-in.
    In production, this should start the real Google OAuth flow.
    """
    flash("Google sign-in is not configured yet. Please continue with email and password for now.", "info")
    return redirect(url_for("auth.login"))


@auth_bp.route("/signup/phone", methods=["GET", "POST"])
def phone_signup():
    """
    Minimal phone-based signup placeholder.
    Currently just informs the user and redirects to the standard signup choice.
    """
    if request.method == "POST":
        flash("Phone-based signup is not fully configured yet. Please sign up with email instead.", "info")
        return redirect(url_for("auth.signup_choice"))

    return render_template("accounts/signup_phone.html")


@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("auth.login"))
