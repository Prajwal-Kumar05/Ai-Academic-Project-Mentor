"""Faculty review workflow, audit trail, two-way feedback threads, and notifications."""
from datetime import datetime, timezone
import hashlib
import uuid

from sqlalchemy.orm import Session

from app.models.project import Project
from app.models.review import MilestoneReview, Notification, ReviewAuditLog, ReviewMessage
from app.models.user import User
from app.repositories import blueprint_repository, project_repository, review_repository
from app.schemas.review import (
    MilestoneReviewCreate,
    MilestoneReviewUpdate,
    StudentMilestoneResponseCreate,
)
from app.services import project_service


class ReviewAuthorizationError(PermissionError):
    pass


class ReviewNotFoundError(LookupError):
    pass


class ReviewValidationError(ValueError):
    pass


def _milestone_metadata(db: Session, project: Project, week_number: int) -> tuple[str, dict]:
    blueprint = blueprint_repository.get_by_project_id(db, project.id)
    if not blueprint or not isinstance(blueprint.planning, dict):
        if 1 <= week_number <= project.duration_weeks:
            return f"Milestone {week_number}", {"week_number": week_number, "status": "pending"}
        raise ReviewValidationError(f"Milestone week {week_number} is out of bounds for this project.")

    milestones = blueprint.planning.get("weekly_milestones") or []
    match = next(
        (m for m in milestones if isinstance(m, dict) and m.get("week_number") == week_number),
        None,
    )
    if match is None:
        raise ReviewValidationError(f"Milestone week {week_number} does not exist in this project's plan.")

    title = match.get("milestone_title") or f"Milestone {week_number}"
    snapshot = {
        "week_number": week_number,
        "milestone_title": title,
        "status": match.get("status", "pending"),
        "expected_completion_date": match.get("expected_completion_date"),
        "deliverables": match.get("deliverables", []),
    }
    return title, snapshot


def _notification_copy(week_number: int, milestone_title: str, review_status: str) -> tuple[str, str]:
    label = f"Milestone {week_number}"
    if milestone_title:
        label = f"Milestone {week_number} ({milestone_title})"
    if review_status == "Approved":
        return "milestone_approved", f"Your {label} has been approved."
    if review_status == "Revision Required":
        return "revision_requested", f"Your faculty guide has requested revisions for {label}."
    if review_status == "Rejected":
        return "milestone_rejected", f"Your faculty guide has rejected {label}."
    return "milestone_reviewed", f"Your faculty guide has reviewed {label}."


def _create_deduped_notification(
    db: Session,
    *,
    user_id: uuid.UUID,
    project: Project,
    milestone_week: int,
    review_id: uuid.UUID | None,
    actor_name: str,
    notification_type: str,
    message: str,
    fingerprint_seed: str,
) -> Notification | None:
    digest = hashlib.sha256(fingerprint_seed.encode("utf-8")).hexdigest()[:32]
    dedup_key = f"{user_id}:{project.id}:{milestone_week}:{notification_type}:{digest}"
    existing = review_repository.get_notification_by_dedup_key(db, dedup_key)
    if existing is not None:
        return None
    notif = Notification(
        user_id=user_id,
        project_id=project.id,
        milestone_week=milestone_week,
        review_id=review_id,
        actor_name=actor_name,
        project_title=project.title,
        notification_type=notification_type,
        message=message,
        dedup_key=dedup_key,
        is_read=False,
    )
    db.add(notif)
    db.flush()
    return notif


def _serialize_review(review: MilestoneReview, logs: list[ReviewAuditLog]) -> dict:
    return {
        "id": str(review.id),
        "project_id": str(review.project_id),
        "week_number": review.week_number,
        "milestone_title": review.milestone_title,
        "faculty_id": str(review.faculty_id),
        "faculty_name": review.faculty_name,
        "review_status": review.review_status,
        "review_comments": review.review_comments,
        "suggestions": review.suggestions,
        "technical_issues": review.technical_issues,
        "needs_faculty_rereview": review.needs_faculty_rereview,
        "submission_snapshot": review.submission_snapshot,
        "created_at": review.created_at.isoformat() if review.created_at else None,
        "updated_at": review.updated_at.isoformat() if review.updated_at else None,
        "audit_logs": [
            {
                "id": str(log.id),
                "action": log.action,
                "previous_status": log.previous_status,
                "new_status": log.new_status,
                "previous_comments": log.previous_comments,
                "new_comments": log.new_comments,
                "previous_suggestions": log.previous_suggestions,
                "new_suggestions": log.new_suggestions,
                "previous_technical_issues": log.previous_technical_issues,
                "new_technical_issues": log.new_technical_issues,
                "changed_by_id": str(log.changed_by_id),
                "changed_by_name": log.changed_by_name,
                "changed_at": log.changed_at.isoformat() if log.changed_at else None,
            }
            for log in logs
        ],
    }


def _serialize_message(msg: ReviewMessage) -> dict:
    return {
        "id": str(msg.id),
        "project_id": str(msg.project_id),
        "review_id": str(msg.review_id) if msg.review_id else None,
        "week_number": msg.week_number,
        "sender_id": str(msg.sender_id),
        "sender_role": msg.sender_role,
        "sender_name": msg.sender_name,
        "message_type": msg.message_type,
        "message": msg.message,
        "revised_work_notes": msg.revised_work_notes,
        "created_at": msg.created_at.isoformat() if msg.created_at else None,
    }


def list_project_reviews_and_messages(db: Session, project_id: uuid.UUID) -> dict:
    reviews = review_repository.list_reviews_by_project(db, project_id)
    logs_map = review_repository.list_audit_logs_for_reviews(db, [r.id for r in reviews])
    messages = review_repository.list_messages_by_project(db, project_id)
    return {
        "reviews": [_serialize_review(r, logs_map.get(r.id, [])) for r in reviews],
        "messages": [_serialize_message(m) for m in messages],
    }


def submit_faculty_review(
    db: Session,
    faculty_user: User,
    project_id: uuid.UUID,
    payload: MilestoneReviewCreate,
) -> dict:
    project = project_repository.get_by_id_with_student(db, project_id)
    if project is None:
        raise ReviewNotFoundError("Project not found.")
    if project.faculty_id != faculty_user.id:
        raise ReviewAuthorizationError("You can only review projects assigned to you.")

    milestone_title, snapshot = _milestone_metadata(db, project, payload.week_number)
    now = datetime.utcnow()

    existing = review_repository.get_latest_review_for_week(db, project.id, payload.week_number)
    if existing is not None and (
        existing.review_status == payload.review_status
        and existing.review_comments == payload.review_comments
        and existing.suggestions == payload.suggestions
        and existing.technical_issues == payload.technical_issues
        and not existing.needs_faculty_rereview
    ):
        logs_map = review_repository.list_audit_logs_for_reviews(db, [existing.id])
        return _serialize_review(existing, logs_map.get(existing.id, []))

    if existing is not None:
        prev_status = existing.review_status
        prev_comments = existing.review_comments
        prev_suggestions = existing.suggestions
        prev_issues = existing.technical_issues
        existing.review_status = payload.review_status
        existing.review_comments = payload.review_comments
        existing.suggestions = payload.suggestions
        existing.technical_issues = payload.technical_issues
        existing.faculty_id = faculty_user.id
        existing.faculty_name = faculty_user.name
        existing.needs_faculty_rereview = False
        existing.submission_snapshot = snapshot
        existing.updated_at = now
        review = existing
        action = "updated"
        message_type = "faculty_followup"
    else:
        prev_status = None
        prev_comments = None
        prev_suggestions = None
        prev_issues = None
        review = MilestoneReview(
            project_id=project.id,
            week_number=payload.week_number,
            milestone_title=milestone_title,
            faculty_id=faculty_user.id,
            faculty_name=faculty_user.name,
            review_status=payload.review_status,
            review_comments=payload.review_comments,
            suggestions=payload.suggestions,
            technical_issues=payload.technical_issues,
            needs_faculty_rereview=False,
            submission_snapshot=snapshot,
            created_at=now,
            updated_at=now,
        )
        db.add(review)
        db.flush()
        action = "created"
        message_type = "faculty_review"

    audit = ReviewAuditLog(
        review_id=review.id,
        action=action,
        previous_status=prev_status,
        new_status=review.review_status,
        previous_comments=prev_comments,
        new_comments=review.review_comments,
        previous_suggestions=prev_suggestions,
        new_suggestions=review.suggestions,
        previous_technical_issues=prev_issues,
        new_technical_issues=review.technical_issues,
        changed_by_id=faculty_user.id,
        changed_by_name=faculty_user.name,
        changed_at=now,
    )
    db.add(audit)

    thread_msg = ReviewMessage(
        project_id=project.id,
        review_id=review.id,
        week_number=payload.week_number,
        sender_id=faculty_user.id,
        sender_role="faculty",
        sender_name=faculty_user.name,
        message_type=message_type,
        message=f"[{review.review_status}] {review.review_comments}"
        + (f"\nSuggestions: {review.suggestions}" if review.suggestions else "")
        + (f"\nTechnical issues: {review.technical_issues}" if review.technical_issues else ""),
        created_at=now,
    )
    db.add(thread_msg)

    notif_type, notif_message = _notification_copy(
        payload.week_number, milestone_title, review.review_status
    )
    _create_deduped_notification(
        db,
        user_id=project.student_id,
        project=project,
        milestone_week=payload.week_number,
        review_id=review.id,
        actor_name=faculty_user.name,
        notification_type=notif_type,
        message=notif_message,
        fingerprint_seed=f"{review.id}:{action}:{review.review_status}:{review.review_comments}:{review.suggestions}:{review.technical_issues}",
    )

    project.updated_at = now
    db.commit()
    db.refresh(review)
    logs_map = review_repository.list_audit_logs_for_reviews(db, [review.id])
    return _serialize_review(review, logs_map.get(review.id, []))


def update_faculty_review(
    db: Session,
    faculty_user: User,
    review_id: uuid.UUID,
    payload: MilestoneReviewUpdate,
) -> dict:
    review = review_repository.get_review_by_id(db, review_id)
    if review is None:
        raise ReviewNotFoundError("Review not found.")
    project = project_repository.get_by_id_with_student(db, review.project_id)
    if project is None or project.faculty_id != faculty_user.id:
        raise ReviewAuthorizationError("You can only update reviews on projects assigned to you.")

    return submit_faculty_review(
        db,
        faculty_user,
        project.id,
        MilestoneReviewCreate(
            week_number=review.week_number,
            review_status=payload.review_status,
            review_comments=payload.review_comments,
            suggestions=payload.suggestions,
            technical_issues=payload.technical_issues,
        ),
    )


def submit_student_milestone_response(
    db: Session,
    student_user: User,
    project_id: uuid.UUID,
    week_number: int,
    payload: StudentMilestoneResponseCreate,
) -> dict:
    project = project_repository.get_by_id_with_student(db, project_id)
    if project is None or project.student_id != student_user.id:
        raise ReviewNotFoundError("Project not found.")

    milestone_title, _ = _milestone_metadata(db, project, week_number)
    if payload.milestone_status:
        project_service.update_milestone_status(
            db, student_user, project_id, week_number, payload.milestone_status
        )

    now = datetime.utcnow()
    review = review_repository.get_latest_review_for_week(db, project.id, week_number)
    if review is not None:
        review.needs_faculty_rereview = True
        review.updated_at = now

    msg = ReviewMessage(
        project_id=project.id,
        review_id=review.id if review else None,
        week_number=week_number,
        sender_id=student_user.id,
        sender_role="student",
        sender_name=student_user.name,
        message_type="revised_submission" if payload.revised_work_notes else "student_response",
        message=payload.message,
        revised_work_notes=payload.revised_work_notes,
        created_at=now,
    )
    db.add(msg)
    db.flush()

    if project.faculty_id:
        action_label = "submitted revised work for" if payload.revised_work_notes else "replied to feedback on"
        _create_deduped_notification(
            db,
            user_id=project.faculty_id,
            project=project,
            milestone_week=week_number,
            review_id=review.id if review else None,
            actor_name=student_user.name,
            notification_type="student_revised" if payload.revised_work_notes else "student_replied",
            message=f"{student_user.name} {action_label} Milestone {week_number} ({milestone_title}).",
            fingerprint_seed=f"{msg.id}:{payload.message}:{payload.revised_work_notes or ''}",
        )

    project.updated_at = now
    db.commit()
    db.refresh(msg)
    return _serialize_message(msg)


def get_project_faculty_feedback_for_ai(db: Session, project_id: uuid.UUID) -> list[dict]:
    """Return structured faculty feedback and recent responses for AI mentor grounding."""
    reviews = review_repository.list_reviews_by_project(db, project_id)
    messages = review_repository.list_messages_by_project(db, project_id)
    by_week_msgs: dict[int, list[dict]] = {}
    for msg in messages[-12:]:
        by_week_msgs.setdefault(msg.week_number, []).append({
            "sender_role": msg.sender_role,
            "sender_name": msg.sender_name,
            "message": msg.message,
            "revised_work_notes": msg.revised_work_notes,
        })

    feedback = []
    for review in reviews:
        feedback.append({
            "week_number": review.week_number,
            "milestone_title": review.milestone_title,
            "faculty_name": review.faculty_name,
            "review_status": review.review_status,
            "review_comments": review.review_comments,
            "suggestions": review.suggestions,
            "technical_issues": review.technical_issues,
            "needs_faculty_rereview": review.needs_faculty_rereview,
            "recent_thread": by_week_msgs.get(review.week_number, []),
        })
    return feedback


def get_notifications_payload(db: Session, user_id: uuid.UUID) -> dict:
    items = review_repository.list_notifications_by_user(db, user_id)
    unread_count = sum(1 for item in items if not item.is_read)
    return {
        "unread_count": unread_count,
        "notifications": [
            {
                "id": str(item.id),
                "project_id": str(item.project_id),
                "milestone_week": item.milestone_week,
                "review_id": str(item.review_id) if item.review_id else None,
                "actor_name": item.actor_name,
                "project_title": item.project_title,
                "notification_type": item.notification_type,
                "message": item.message,
                "is_read": item.is_read,
                "created_at": item.created_at.replace(tzinfo=timezone.utc).isoformat()
                if item.created_at
                else None,
            }
            for item in items
        ],
    }


def mark_notification_read(
    db: Session, user_id: uuid.UUID, notification_id: uuid.UUID
) -> bool:
    notif = review_repository.get_notification_for_user(db, user_id, notification_id)
    if notif is None:
        return False
    notif.is_read = True
    db.commit()
    return True


def mark_all_notifications_read(db: Session, user_id: uuid.UUID) -> int:
    count = review_repository.mark_all_read_for_user(db, user_id)
    db.commit()
    return count
