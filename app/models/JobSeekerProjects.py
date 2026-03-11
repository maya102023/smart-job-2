import uuid
from datetime import datetime
from sqlalchemy import Column, String, Text, ForeignKey
from .. import db

class JobSeekerProject(db.Model):
    """
    Stores individual projects of a JobSeeker.
    Used for AI matching and detailed CV info.
    """
    __tablename__ = 'job_seeker_projects'

    project_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    job_seeker_id = Column(String(36), ForeignKey('job_seekers.job_seeker_id'), nullable=False)
    
    # Project details
    title = Column(String(255), nullable=False)
    description = Column(Text)
    technologies = Column(Text)  # e.g., JSON string or comma-separated
    start_date = Column(db.DateTime)
    end_date = Column(db.DateTime, nullable=True)  # nullable if ongoing

    # Timestamps
    created_at = Column(db.DateTime, default=datetime.utcnow)
    updated_at = Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<Project {self.title} ({self.job_seeker_id})>"