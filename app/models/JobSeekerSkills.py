import uuid
from datetime import datetime
from sqlalchemy import Column, String, Integer, ForeignKey
from .. import db

class JobSeekerSkill(db.Model):
    """
    Stores individual skills for job seekers.
    """
    __tablename__ = 'job_seeker_skills'

    # Primary key
    skill_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))

    # Foreign key to JobSeeker
    job_seeker_id = Column(String(36), ForeignKey('job_seekers.job_seeker_id'), nullable=False)

    # Skill details
    skill_name = Column(String(255), nullable=False)
    proficiency_level = Column(String(50))  # e.g., beginner, intermediate, expert

    # Timestamps
    created_at = Column(db.DateTime, default=datetime.utcnow)
    updated_at = Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<JobSeekerSkill {self.skill_name} ({self.proficiency_level})>"