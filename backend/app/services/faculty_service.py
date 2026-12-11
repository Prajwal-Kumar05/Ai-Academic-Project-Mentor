"""Faculty monitoring aggregation, project supervision, health indicators, and mentor summaries."""
from datetime import date, datetime, timezone
from pathlib import Path
import sys
import uuid

from sqlalchemy.orm import Session

_root = str(Path(__file__).resolve().parent.parent.parent.parent)
if _root not in sys.path:
    sys.path.insert(0, _root)

from ai_engine.mentor.faculty_summaries import (
    calculate_project_health,
    summarize_faculty_portfolio,
    summarize_single_project_for_faculty,
)
from app.models.project import Project
from app.models.user import User
from app.repositories import (
    blueprint_repository,
    project_repository,
    review_repository,
    student_repository,
    user_repository,
)
from app.services import review_service
from app.services.project_service import _with_milestone_tracking


class FacultyAuthorizationError(PermissionError):
    pass


def list_faculty_guides(db: Session) -> list[dict]:
    faculty_users = user_repository.list_faculty(db)
    return [
        {
            "id": str(user.id),
            "name": user.name,
            "email": user.email,
            "department": user.department,
        }
        for user in faculty_users
    ]


def _derive_risk_summary(risk_section: dict | None, has_blueprint: bool) -> tuple[str, int]:
    if not has_blueprint or not isinstance(risk_section, dict):
        return "unknown", 0
    risks = risk_section.get("risks") or []
    if not isinstance(risks, list) or not risks:
        return "low", 0

    high_impact = 0
    critical_pairs = 0
    medium_count = 0
    for item in risks:
        if not isinstance(item, dict):
            continue
        impact = str(item.get("impact", "")).lower()
        likelihood = str(item.get("likelihood", "")).lower()
        if impact == "high":
            high_impact += 1
        if impact == "high" and likelihood == "high":
            critical_pairs += 1
        if impact == "medium" or likelihood == "medium":
            medium_count += 1

    if critical_pairs >= 1 or high_impact >= 3:
        return "high", high_impact
    if high_impact >= 1 or medium_count >= 1:
        return "medium", high_impact
    return "low", high_impact


def _build_monitoring_record(db: Session, project: Project) -> tuple[dict, dict]:
    """Return (health_item_dict, ai_record_dict) for an assigned project."""
    blueprint = blueprint_repository.get_by_project_id(db, project.id)
    student = getattr(project, "student", None)
    profile = student_repository.get_profile(db, project.student_id)
    reviews = review_repository.list_reviews_by_project(db, project.id)
    reviews_by_week = {r.week_number: r for r in reviews}
    today_iso = date.today().isoformat()

    has_blueprint = blueprint is not None
    planning = (
        _with_milestone_tracking(
            {"planning": blueprint.planning or {}},
            project.duration_weeks,
            project.created_at.date(),
        )["planning"]
        if blueprint
        else {}
    )
    milestones = planning.get("weekly_milestones") or []
    reported_tasks = planning.get("reported_tasks") or []
    checkins = planning.get("weekly_checkins") or []
    generated_docs = planning.get("generated_documents") or []

    tasks_for_health: list[dict] = []
    pending_review_count = 0
    needs_rereview_count = 0

    for m in milestones:
        if not isinstance(m, dict):
            continue
        week = m.get("week_number")
        status = str(m.get("status", "pending")).lower()
        due = m.get("expected_completion_date")
        is_overdue = bool(due and str(due)[:10] < today_iso and status != "completed")
        tasks_for_health.append({
            "title": m.get("milestone_title") or f"Week {week}",
            "status": status,
            "due_date": due,
            "is_overdue": is_overdue,
        })
        rev = reviews_by_week.get(week)
        if rev and rev.needs_faculty_rereview:
            needs_rereview_count += 1
            pending_review_count += 1
        elif status in {"completed", "in_progress"} and (rev is None or rev.review_status == "Under Review"):
            pending_review_count += 1

    if not tasks_for_health and isinstance(reported_tasks, list):
        for t in reported_tasks:
            if not isinstance(t, dict):
                continue
            status = str(t.get("status", "pending")).lower()
            due = t.get("due_date") or t.get("deadline")
            is_overdue = bool(due and str(due)[:10] < today_iso and status not in {"completed", "complete", "done"})
            tasks_for_health.append({
                "title": t.get("title") or "Task",
                "status": status,
                "due_date": due,
                "is_overdue": is_overdue,
            })

    risk_level, high_risk_count = _derive_risk_summary(
        blueprint.risk if blueprint else None, has_blueprint
    )
    latest_checkin = checkins[-1] if checkins else None
    latest_confidence = (
        latest_checkin.get("confidence") if isinstance(latest_checkin, dict) else None
    )
    latest_blockers = (
        list(latest_checkin.get("reported_blockers") or [])
        if isinstance(latest_checkin, dict)
        else []
    )

    department = project.department or (profile.department if profile else None)
    student_name = student.name if student else None
    student_email = student.email if student else None

    ai_record = {
        "id": str(project.id),
        "title": project.title,
        "student_name": student_name,
        "department": department,
        "guide_name": project.guide_name,
        "duration_weeks": project.duration_weeks,
        "tasks": tasks_for_health,
        "risk_level": risk_level,
        "high_risk_count": high_risk_count,
        "latest_confidence": latest_confidence,
        "checkin_count": len(checkins),
        "latest_blockers": latest_blockers,
        "has_blueprint": has_blueprint,
    }
    health = calculate_project_health(ai_record)

    pending_milestones = [m for m in milestones if isinstance(m, dict) and m.get("status") != "completed"]
    next_milestone = min(
        (m for m in pending_milestones if m.get("expected_completion_date")),
        key=lambda m: m["expected_completion_date"],
        default=None,
    )

    latest_review = max(reviews, key=lambda r: r.updated_at, default=None)

    item = {
        **health,
        "project_id": str(project.id),
        "description": project.description,
        "student_id": str(project.student_id),
        "student_name": student_name,
        "student_email": student_email,
        "department": department,
        "domain": project.domain,
        "faculty_id": str(project.faculty_id) if project.faculty_id else None,
        "guide_name": project.guide_name,
        "duration_weeks": project.duration_weeks,
        "team_size": project.team_size,
        "status": project.status,
        "has_blueprint": has_blueprint,
        "latest_blockers": latest_blockers,
        "next_milestone": next_milestone.get("milestone_title") if next_milestone else None,
        "next_deadline": next_milestone.get("expected_completion_date") if next_milestone else None,
        "generated_documents_count": len(generated_docs),
        "pending_review_count": pending_review_count,
        "needs_rereview_count": needs_rereview_count,
        "latest_review_status": latest_review.review_status if latest_review else None,
        "created_at": project.created_at.isoformat() if project.created_at else None,
        "updated_at": (project.updated_at or project.created_at).isoformat() if (project.updated_at or project.created_at) else None,
    }
    return item, ai_record


def _assigned_projects(db: Session, current_user: User) -> list[Project]:
    return project_repository.list_by_faculty(db, current_user.id)


def _apply_filters(
    pairs: list[tuple[dict, dict]],
    *,
    search: str | None = None,
    department: str | None = None,
    health_status: str | None = None,
    guide_name: str | None = None,
    project_ids: list[uuid.UUID] | None = None,
    sort_by: str = "updated_desc",
) -> list[tuple[dict, dict]]:
    id_set = {str(pid) for pid in project_ids} if project_ids else None
    search_q = search.strip().lower() if search and search.strip() else None
    dept_q = department.strip().lower() if department and department.strip() else None
    health_q = health_status.strip().lower() if health_status and health_status.strip() else None
    guide_q = guide_name.strip().lower() if guide_name and guide_name.strip() else None

    filtered: list[tuple[dict, dict]] = []
    for item, record in pairs:
        if id_set is not None and item["project_id"] not in id_set:
            continue
        if dept_q and (item.get("department") or "").lower() != dept_q:
            continue
        if health_q and item.get("health_status", "").lower() != health_q:
            continue
        if guide_q and guide_q not in (item.get("guide_name") or "").lower():
            continue
        if search_q:
            haystack = " ".join(
                str(item.get(k) or "")
                for k in ("project_title", "description", "student_name", "student_email", "domain", "department", "guide_name")
            ).lower()
            if search_q not in haystack:
                continue
        filtered.append((item, record))

    if sort_by == "completion_asc":
        filtered.sort(key=lambda pair: pair[0]["completion_percentage"])
    elif sort_by == "completion_desc":
        filtered.sort(key=lambda pair: pair[0]["completion_percentage"], reverse=True)
    elif sort_by == "health_score_asc":
        filtered.sort(key=lambda pair: pair[0]["health_score"])
    elif sort_by == "created_desc":
        filtered.sort(key=lambda pair: pair[0].get("created_at") or "", reverse=True)
    else:
        filtered.sort(key=lambda pair: pair[0].get("updated_at") or "", reverse=True)

    return filtered


def get_faculty_dashboard(
    db: Session,
    current_user: User,
    *,
    search: str | None = None,
    department: str | None = None,
    health_status: str | None = None,
    guide_name: str | None = None,
    sort_by: str = "updated_desc",
) -> dict:
    raw_projects = _assigned_projects(db, current_user)
    all_pairs = [_build_monitoring_record(db, p) for p in raw_projects]

    departments = sorted({item["department"] for item, _ in all_pairs if item.get("department")})
    guides = sorted({item["guide_name"] for item, _ in all_pairs if item.get("guide_name")})

    filtered = _apply_filters(
        all_pairs,
        search=search,
        department=department,
        health_status=health_status,
        guide_name=guide_name,
        sort_by=sort_by,
    )
    items = [item for item, _ in filtered]

    total = len(items)
    unique_students = len({i["student_id"] for i in items})
    completed_projects = sum(
        1 for i in items if i.get("status") == "completed" or (i["total_tasks"] > 0 and i["completion_percentage"] >= 100)
    )
    in_progress_projects = max(total - completed_projects, 0)
    on_track = sum(1 for i in items if i["health_status"] == "On track")
    needs_attention = sum(1 for i in items if i["health_status"] == "Needs attention")
    at_risk = sum(1 for i in items if i["health_status"] == "At risk")
    pending_reviews = sum(i.get("pending_review_count", 0) for i in items)
    avg_completion = round(sum(i["completion_percentage"] for i in items) / total, 1) if total else 0.0
    total_overdue = sum(i["overdue_tasks"] for i in items)
    low_confidence = sum(
        1 for i in items
        if i.get("latest_confidence") is not None and i["latest_confidence"] <= 2
    )
    without_blueprint = sum(1 for i in items if not i.get("has_blueprint"))

    project_ids = [p.id for p in raw_projects]
    title_by_id = {str(p.id): p.title for p in raw_projects}
    recent_msgs = review_repository.list_recent_student_messages_for_projects(db, project_ids, limit=10)
    recent_updates = [
        {
            "id": str(msg.id),
            "project_id": str(msg.project_id),
            "project_title": title_by_id.get(str(msg.project_id), "Project"),
            "week_number": msg.week_number,
            "student_name": msg.sender_name,
            "message_type": msg.message_type,
            "message": msg.message,
            "revised_work_notes": msg.revised_work_notes,
            "created_at": msg.created_at.isoformat() if msg.created_at else None,
        }
        for msg in recent_msgs
    ]

    return {
        "view_scope": "faculty_portfolio",
        "user_role": current_user.role,
        "overview": {
            "total_projects": total,
            "total_assigned_projects": total,
            "total_student_teams": unique_students,
            "projects_in_progress": in_progress_projects,
            "projects_completed": completed_projects,
            "projects_requiring_attention": needs_attention + at_risk,
            "pending_milestone_reviews": pending_reviews,
            "recent_student_updates": len(recent_updates),
            "on_track_count": on_track,
            "needs_attention_count": needs_attention,
            "at_risk_count": at_risk,
            "average_completion": avg_completion,
            "total_overdue_milestones": total_overdue,
            "low_confidence_count": low_confidence,
            "projects_without_blueprint": without_blueprint,
        },
        "projects": items,
        "recent_updates": recent_updates,
        "available_departments": departments,
        "available_guides": guides,
        "latest_summary": None,
    }


def generate_faculty_portfolio_summary(
    db: Session,
    current_user: User,
    *,
    project_ids: list[uuid.UUID] | None = None,
    search: str | None = None,
    department: str | None = None,
    health_status: str | None = None,
    guide_name: str | None = None,
) -> dict:
    raw_projects = _assigned_projects(db, current_user)
    all_pairs = [_build_monitoring_record(db, p) for p in raw_projects]
    filtered = _apply_filters(
        all_pairs,
        search=search,
        department=department,
        health_status=health_status,
        guide_name=guide_name,
        project_ids=project_ids,
    )
    ai_records = [record for _, record in filtered]
    summary = summarize_faculty_portfolio(ai_records)
    summary["view_scope"] = "faculty_portfolio"
    summary["generated_at"] = datetime.now(timezone.utc).isoformat()
    return summary


def get_faculty_project_detail(
    db: Session,
    current_user: User,
    project_id: uuid.UUID,
) -> dict | None:
    project = project_repository.get_by_id_with_student(db, project_id)
    if project is None:
        return None
    if project.faculty_id != current_user.id:
        raise FacultyAuthorizationError("You can only inspect projects assigned to you.")

    item, _ = _build_monitoring_record(db, project)
    blueprint = blueprint_repository.get_by_project_id(db, project.id)
    profile = student_repository.get_profile(db, project.student_id)
    skills = student_repository.get_skills(db, project.student_id)

    planning = (
        _with_milestone_tracking(
            {"planning": blueprint.planning or {}},
            project.duration_weeks,
            project.created_at.date(),
        )["planning"]
        if blueprint
        else {}
    )
    review_bundle = review_service.list_project_reviews_and_messages(db, project.id)
    reviews_by_week = {r["week_number"]: r for r in review_bundle["reviews"]}
    milestones = []
    for m in planning.get("weekly_milestones", []):
        if isinstance(m, dict):
            milestones.append({**m, "faculty_review": reviews_by_week.get(m.get("week_number"))})

    return {
        "project": item,
        "student_profile": {
            "name": project.student.name if project.student else None,
            "email": project.student.email if project.student else None,
            "institution": profile.institution if profile else None,
            "department": profile.department if profile else None,
            "semester": profile.semester if profile else None,
            "graduation_year": profile.graduation_year if profile else None,
            "skills": [
                {"name": s.skill_name, "level": s.proficiency_level}
                for s in skills
            ],
        },
        "blueprint": {
            "feasibility": blueprint.feasibility if blueprint else None,
            "scope": blueprint.scope if blueprint else None,
            "technology": blueprint.technology if blueprint else None,
            "risk": blueprint.risk if blueprint else None,
            "quality_report": blueprint.quality_report if blueprint else None,
        },
        "weekly_milestones": milestones,
        "weekly_checkins": planning.get("weekly_checkins", []),
        "reported_tasks": planning.get("reported_tasks", []),
        "latest_progress_analysis": planning.get("latest_progress_analysis"),
        "latest_plan_adjustment_proposal": planning.get("latest_plan_adjustment_proposal"),
        "generated_documents": planning.get("generated_documents", []),
        "reviews": review_bundle["reviews"],
        "review_messages": review_bundle["messages"],
    }


def generate_faculty_project_summary(
    db: Session,
    current_user: User,
    project_id: uuid.UUID,
) -> dict | None:
    project = project_repository.get_by_id_with_student(db, project_id)
    if project is None:
        return None
    if project.faculty_id != current_user.id:
        raise FacultyAuthorizationError("You can only summarize projects assigned to you.")

    _, ai_record = _build_monitoring_record(db, project)
    result = summarize_single_project_for_faculty(ai_record)
    result["generated_at"] = datetime.now(timezone.utc).isoformat()
    return result
