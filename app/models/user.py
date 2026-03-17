import uuid
from datetime import datetime
from sqlalchemy.dialects.postgresql import UUID  # For PostgreSQL; for MySQL we’ll use String
from sqlalchemy import Column, String, Boolean, Enum, DateTime, UniqueConstraint
from .. import db  # Import SQLAlchemy instance

class User(db.Model):
    """
    User table:
    Stores all users (job seekers, recruiters, admins)
    """
    __tablename__ = 'users'

    # Primary key: UUID for security
    user_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))

    # Email (unique per role, not globally)
    email = Column(String(255), nullable=False)

    # Hashed password
    password_hash = Column(String(255), nullable=False)

    # Role: job_seeker / recruiter / admin
    role = Column(Enum('job_seeker', 'recruiter', 'admin', name='user_roles'), nullable=False)

    # Soft delete flag
    is_active = Column(Boolean, default=True)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Application-level uniqueness: same email can exist for different roles,
    # but not twice for the same role.
    __table_args__ = (
        UniqueConstraint("email", "role", name="uq_users_email_role"),
    )

    def __repr__(self):
        return f"<User {self.email} ({self.role})>"