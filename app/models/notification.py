import uuid
from datetime import datetime
from sqlalchemy import Column, String, Boolean, ForeignKey, Enum, DateTime
from .. import db

class Notification(db.Model):
    """
    Notification table:
    Stores notifications sent to JobSeekers or Recruiters for jobs or AI suggestions
    """
    __tablename__ = 'notifications'

    # Primary key UUID
    notification_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))

    # Recipient: can be job seeker or recruiter
    job_seeker_id = Column(String(36), ForeignKey('job_seekers.job_seeker_id'), nullable=True)
    recruiter_id = Column(String(36), ForeignKey('recruiters.recruiter_id'), nullable=True)

    # Optional related job/application
    job_id = Column(String(36), ForeignKey('jobs.job_id'), nullable=True)
    application_id = Column(String(36), ForeignKey('applications.application_id'), nullable=True)

    # Notification content
    message = Column(String(255), nullable=False)
    notification_type = Column(
        Enum(
            'new_job_match',
            'application_status',
            'reminder',
            'ai_suggestion',
            name='notification_type_enum'
        ),
        nullable=False
    )
    action_link = Column(String(255), nullable=True)  # e.g., URL or ID to navigate in UI
    is_read = Column(Boolean, default=False)

    # Optional response from job seeker for actionable notifications
    job_seeker_response = Column(
        Enum('yes', 'no', name='job_seeker_response_enum'),
        nullable=True,
    )
    responded_at = Column(DateTime, nullable=True)

    # Timestamps
    created_at = Column(db.DateTime, default=datetime.utcnow)
    updated_at = Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        target = self.job_seeker_id or self.recruiter_id
        return f"<Notification {self.notification_id} to {target} - {self.notification_type}>"