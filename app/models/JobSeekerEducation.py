import uuid
from datetime import datetime
from sqlalchemy import Column, String, Date, ForeignKey, Text
from .. import db

class JobSeekerEducation(db.Model):
    """
    Stores education entries for a job seeker.
    """
    __tablename__ = 'job_seeker_education'

    # Primary key
    education_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))

    # Foreign key to JobSeeker
    job_seeker_id = Column(String(36), ForeignKey('job_seekers.job_seeker_id'), nullable=False)

    # Education details
    institution_name = Column(String(255), nullable=False)
    degree = Column(String(255))  # e.g., BSc, MSc
    field_of_study = Column(String(255))  # e.g., Computer Science
    start_date = Column(Date, nullable=True)
    end_date = Column(Date, nullable=True)
    description = Column(Text)  # optional notes or achievements

    # Timestamps
    created_at = Column(db.DateTime, default=datetime.utcnow)
    updated_at = Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<JobSeekerEducation {self.degree} in {self.field_of_study}>"