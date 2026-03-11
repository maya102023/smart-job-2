import uuid
from datetime import datetime
from sqlalchemy import Column, String, Text, Integer, Enum, ForeignKey, Boolean, DateTime
from .. import db

class Job(db.Model):
    """
    Job table:
    Stores jobs posted by companies and managed by recruiters
    Supports AI matching, notifications, and dynamic application tracking
    """
    __tablename__ = 'jobs'

    # Primary key UUID
    job_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))

    # Foreign keys
    recruiter_id = Column(String(36), ForeignKey('recruiters.recruiter_id'), nullable=False)

    # Job details
    title = Column(String(255), nullable=False)
    description = Column(Text)
    required_skills = Column(Text)  # text or JSON of skills
    experience_required = Column(Integer)  # in years
    salary_range = Column(String(50))
    location = Column(String(255))
    job_type = Column(Enum('remote', 'onsite', 'hybrid', name='job_type'))
    is_active = Column(Boolean, default=True)  # Active / closed job

    # AI & notifications
    ai_matched = Column(Boolean, default=False)  # Indicates if AI processed match for job seekers
    last_ai_run_at = Column(DateTime)  # last timestamp AI calculated matches
    notify_job_seekers = Column(Boolean, default=True)  # Send notifications for matched seekers

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<Job {self.title} ({self.location})>"