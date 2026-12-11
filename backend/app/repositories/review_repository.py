import uuid

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.review import MilestoneReview, Notification, ReviewAuditLog, ReviewMessage


def list_reviews_by_project(db: Session, project_id: uuid.UUID) -> list[MilestoneReview]:
    stmt = (
        select(MilestoneReview)
        .where(MilestoneReview.project_id == project_id)
        .order_by(MilestoneReview.week_number.asc(), MilestoneReview.updated_at.desc())
    )
    return list(db.scalars(stmt).all())


def get_review_by_id(db: Session, review_id: uuid.UUID) -> MilestoneReview | None:
    return db.get(MilestoneReview, review_id)


def get_latest_review_for_week(
    db: Session, project_id: uuid.UUID, week_number: int
) -> MilestoneReview | None:
    stmt = (
        select(MilestoneReview)
        .where(
            MilestoneReview.project_id == project_id,
            MilestoneReview.week_number == week_number,
        )
        .order_by(MilestoneReview.updated_at.desc())
    )
    return db.scalar(stmt)


def list_audit_logs_for_reviews(
    db: Session, review_ids: list[uuid.UUID]
) -> dict[uuid.UUID, list[ReviewAuditLog]]:
    if not review_ids:
        return {}
    stmt = (
        select(ReviewAuditLog)
        .where(ReviewAuditLog.review_id.in_(review_ids))
        .order_by(ReviewAuditLog.changed_at.desc())
    )
    grouped: dict[uuid.UUID, list[ReviewAuditLog]] = {rid: [] for rid in review_ids}
    for log in db.scalars(stmt).all():
        grouped.setdefault(log.review_id, []).append(log)
    return grouped


def list_messages_by_project(db: Session, project_id: uuid.UUID) -> list[ReviewMessage]:
    stmt = (
        select(ReviewMessage)
        .where(ReviewMessage.project_id == project_id)
        .order_by(ReviewMessage.created_at.asc())
    )
    return list(db.scalars(stmt).all())


def list_recent_student_messages_for_projects(
    db: Session, project_ids: list[uuid.UUID], limit: int = 10
) -> list[ReviewMessage]:
    if not project_ids:
        return []
    stmt = (
        select(ReviewMessage)
        .where(
            ReviewMessage.project_id.in_(project_ids),
            ReviewMessage.sender_role == "student",
        )
        .order_by(ReviewMessage.created_at.desc())
        .limit(limit)
    )
    return list(db.scalars(stmt).all())


def get_notification_by_dedup_key(db: Session, dedup_key: str) -> Notification | None:
    return db.scalar(select(Notification).where(Notification.dedup_key == dedup_key))


def list_notifications_by_user(
    db: Session, user_id: uuid.UUID, limit: int = 50
) -> list[Notification]:
    stmt = (
        select(Notification)
        .where(Notification.user_id == user_id)
        .order_by(Notification.created_at.desc())
        .limit(limit)
    )
    return list(db.scalars(stmt).all())


def get_notification_for_user(
    db: Session, user_id: uuid.UUID, notification_id: uuid.UUID
) -> Notification | None:
    stmt = select(Notification).where(
        Notification.id == notification_id,
        Notification.user_id == user_id,
    )
    return db.scalar(stmt)


def mark_all_read_for_user(db: Session, user_id: uuid.UUID) -> int:
    result = db.execute(
        update(Notification)
        .where(Notification.user_id == user_id, Notification.is_read.is_(False))
        .values(is_read=True)
    )
    db.flush()
    return int(result.rowcount or 0)
