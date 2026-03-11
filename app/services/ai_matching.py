from typing import List, Tuple

from app import db
from app.models.job_seeker import JobSeeker
from app.models.JobSeekerSkills import JobSeekerSkill
from app.models.job import Job
from app.models.notification import Notification
from app.models.ai_action import AIAction


def _job_seeker_skill_set(job_seeker: JobSeeker) -> List[str]:
    """
    Build a normalized list of skills for a job seeker from both the
    dedicated skills table and the legacy free-text `skills` field.
    """
    skills = set()

    # Structured skills
    structured = JobSeekerSkill.query.filter_by(job_seeker_id=job_seeker.job_seeker_id).all()
    for s in structured:
        if s.skill_name:
            skills.add(s.skill_name.strip().lower())

    # Fallback: parse comma-separated skills from JobSeeker.skills
    if job_seeker.skills:
        for part in str(job_seeker.skills).split(","):
            name = part.strip().lower()
            if name:
                skills.add(name)

    return list(skills)


def _job_required_skill_set(job: Job) -> List[str]:
    """
    Normalize job required skills from the free-text field.
    """
    skills = set()
    if job.required_skills:
        for part in str(job.required_skills).split(","):
            name = part.strip().lower()
            if name:
                skills.add(name)
    return list(skills)


def score_job_for_job_seeker(job_seeker: JobSeeker, job: Job) -> float:
    """
    Simple overlap-based scoring between job seeker skills and job
    required skills. This is intentionally lightweight so the system
    works without external AI services, but the function can later be
    swapped out for an embedding/LLM-based scorer.
    """
    seeker_skills = set(_job_seeker_skill_set(job_seeker))
    job_skills = set(_job_required_skill_set(job))

    if not seeker_skills or not job_skills:
        return 0.0

    common = seeker_skills.intersection(job_skills)
    if not common:
        return 0.0

    # Jaccard-like similarity
    score = len(common) / len(seeker_skills.union(job_skills))
    return round(score * 100, 2)


def get_top_job_matches(job_seeker: JobSeeker, limit: int = 10) -> List[Tuple[Job, float]]:
    """
    Return a ranked list of jobs with match scores for a given job seeker.
    Only active jobs are considered.
    """
    active_jobs = Job.query.filter_by(is_active=True).all()
    scored = []

    for job in active_jobs:
        score = score_job_for_job_seeker(job_seeker, job)
        if score > 0:
            scored.append((job, score))

    scored.sort(key=lambda x: x[1], reverse=True)
    return scored[:limit]


def generate_match_notifications(job_seeker: JobSeeker, limit: int = 5) -> List[Notification]:
    """
    Generate (and persist) notifications for top job matches for the
    given job seeker. Also logs an AIAction entry for observability.
    """
    matches = get_top_job_matches(job_seeker, limit=limit)

    created_notifications: List[Notification] = []

    for job, score in matches:
        # Avoid creating duplicate notifications for the same job+seeker
        existing = Notification.query.filter_by(
            job_seeker_id=job_seeker.job_seeker_id,
            job_id=job.job_id,
            notification_type="new_job_match",
        ).first()
        if existing:
            continue

        message = f"New job match: {job.title} in {job.location} (match score {score}%)"
        notification = Notification(
            job_seeker_id=job_seeker.job_seeker_id,
            job_id=job.job_id,
            message=message,
            notification_type="new_job_match",
            action_link=None,
        )
        db.session.add(notification)
        db.session.flush()  # get notification_id

        ai_action = AIAction(
            action_type="job_suggestion",
            job_seeker_id=job_seeker.job_seeker_id,
            job_id=job.job_id,
            notification_id=notification.notification_id,
            result_score=score,
            payload=None,
            processed=False,
        )
        db.session.add(ai_action)

        created_notifications.append(notification)

    if created_notifications:
        db.session.commit()

    return created_notifications

