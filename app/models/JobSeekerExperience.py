import uuid
from datetime import datetime
from sqlalchemy import Column, String, Integer, Date, ForeignKey, Text
from .. import db

class JobSeekerExperience(db.Model):
    """
    Stores work experience entries for a job seeker.
    """
    __tablename__ = 'job_seeker_experience'

    # Primary key
    experience_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))

    # Foreign key to JobSeeker
    job_seeker_id = Column(String(36), ForeignKey('job_seekers.job_seeker_id'), nullable=False)

    # Experience details
    job_title = Column(String(255), nullable=False)
    company_name = Column(String(255), nullable=False)
    start_date = Column(Date, nullable=True)
    end_date = Column(Date, nullable=True)  # null if currently working
    description = Column(Text)

    # Optional: years automatically calculated (or derived)
    years = Column(Integer)

    # Timestamps
    created_at = Column(db.DateTime, default=datetime.utcnow)
    updated_at = Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<JobSeekerExperience {self.job_title} at {self.company_name}>"