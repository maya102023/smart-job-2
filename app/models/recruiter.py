import uuid
from datetime import datetime
from sqlalchemy import Column, String, ForeignKey
from .. import db

class Recruiter(db.Model):
    """
    Recruiter profile table:
    Stores additional info for users with role 'recruiter'
    """
    __tablename__ = 'recruiters'

    # Primary key UUID
    recruiter_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))

    # Foreign key to User table
    user_id = Column(String(36), ForeignKey('users.user_id'), nullable=False)

    # Profile info
    full_name = Column(String(255), nullable=False)
    phone_number = Column(String(20))
    company_id = Column(String(36), ForeignKey('companies.company_id'), nullable=True)
    position_title = Column(String(255))

    # Timestamps
    created_at = Column(db.DateTime, default=datetime.utcnow)
    updated_at = Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<Recruiter {self.full_name}>"