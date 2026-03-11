import uuid
from datetime import datetime
from sqlalchemy import Column, String, Integer, Text, Boolean, DateTime, ForeignKey
from .. import db

class JobSeeker(db.Model):
    """
    JobSeeker profile table:
    Stores additional info for users with role 'job_seeker'
    """
    __tablename__ = 'job_seekers'

    # Primary key UUID
    job_seeker_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))

    # Foreign key to User table
    user_id = Column(String(36), ForeignKey('users.user_id'), nullable=False)

    # Profile info
    full_name = Column(String(255), nullable=False)
    phone_number = Column(String(20))
    cv_file_path = Column(String(255))  # path to uploaded CV
    skills = Column(Text)  # text or JSON string of skills
    experience_years = Column(Integer)
    location = Column(String(255))

    # AI copilot features
    preferences = Column(Text)  # JSON string for preferred job types, locations, salary, etc.
    notifications_enabled = Column(Boolean, default=True)
    auto_apply_enabled = Column(Boolean, default=False)
    last_ai_run = Column(DateTime)  # last time AI processed this profile

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<JobSeeker {self.full_name}>"