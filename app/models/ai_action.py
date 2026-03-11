import uuid
from datetime import datetime
from sqlalchemy import Column, String, Float, Enum, ForeignKey, Text, Boolean
from .. import db

class AIAction(db.Model):
    """
    AIAction table:
    Logs all AI activities for JobSeekers and Recruiters
    """
    __tablename__ = 'ai_actions'

    # Primary key UUID
    ai_action_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))

    # Action type
    action_type = Column(
        Enum(
            'cv_analysis', 
            'job_suggestion', 
            'applicant_ranking', 
            name='ai_action_type'
        ),
        nullable=False
    )

    # Foreign keys (nullable depending on action)
    job_seeker_id = Column(String(36), ForeignKey('job_seekers.job_seeker_id'), nullable=True)
    recruiter_id = Column(String(36), ForeignKey('recruiters.recruiter_id'), nullable=True)
    job_id = Column(String(36), ForeignKey('jobs.job_id'), nullable=True)
    notification_id = Column(String(36), ForeignKey('notifications.notification_id'), nullable=True)

    # Optional result: match score, ranking info, JSON payload, etc.
    result_score = Column(Float, nullable=True)
    payload = Column(Text, nullable=True)  # JSON string with extra info

    # Status flags
    processed = Column(Boolean, default=False)  # has the AI action been applied/used?

    # Timestamps
    created_at = Column(db.DateTime, default=datetime.utcnow)
    updated_at = Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        target = self.job_seeker_id or self.recruiter_id
        return f"<AIAction {self.action_type} for {target} - Processed: {self.processed}>"