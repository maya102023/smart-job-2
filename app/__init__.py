# app/__init__.py
from flask import Flask, render_template
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate

db = SQLAlchemy()
migrate = Migrate()

def create_app():
    app = Flask(__name__)
    app.secret_key = "your_secret_key_here"

    # DB config
    app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:Mayamikh123##@localhost/smart_job_db2'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    # Init DB and Migrate
    db.init_app(app)
    migrate.init_app(app, db)

    # Import models so that migrations and the ORM
    # are aware of all tables used by the application.
    from .models.user import User
    from .models.job_seeker import JobSeeker
    from .models.company import Company
    from .models.recruiter import Recruiter
    from .models.JobSeekerSkills import JobSeekerSkill
    from .models.JobSeekerExperience import JobSeekerExperience
    from .models.JobSeekerEducation import JobSeekerEducation
    from .models.JobSeekerProjects import JobSeekerProject
    from .models.job import Job
    from .models.application import Application
    from .models.notification import Notification
    from .models.ai_action import AIAction

    # Register blueprints
    from .controllers.jobseeker_controller import jobseeker_bp
    app.register_blueprint(jobseeker_bp)

    from .controllers.employer_controller import employer_bp
    app.register_blueprint(employer_bp)  # now /employer/signup will work
    from .controllers.auth_controller import auth_bp
    app.register_blueprint(auth_bp)

    # Home / landing page
    @app.route("/")
    def home():
        return render_template("home.html")

    return app