import uuid
from datetime import datetime
from sqlalchemy import Column, String, Text
from .. import db

class Company(db.Model):
    """
    Company table:
    Stores information about companies posting jobs
    """
    __tablename__ = 'companies'

    # Primary key UUID
    company_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))

    # Basic company info
    name = Column(String(255), nullable=False)
    email = Column(String(255))
    phone_number = Column(String(20))
    location = Column(String(255))
    industry = Column(String(255))
    description = Column(Text)

    # Timestamps
    created_at = Column(db.DateTime, default=datetime.utcnow)
    updated_at = Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<Company {self.name}>"