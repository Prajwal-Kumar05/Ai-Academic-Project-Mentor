import logging
import uuid
from copy import deepcopy
from datetime import date, datetime, timedelta
from pathlib import Path
import sys
from sqlalchemy.orm import Session

# Ensure project root is in sys.path so ai_engine is accessible
_root = str(Path(__file__).resolve().parent.parent.parent.parent)
if _root not in sys.path:
    sys.path.insert(0, _root)

from ai_engine.workflows.blueprint_graph import generate_blueprint
from app.models.project import Project
from app.models.user import User
from app.repositories import blueprint_repository, project_repository, review_repository, student_repository, user_repository
from app.schemas.project import BlueprintPreviewRequest, ProjectCreate

logger = logging.getLogger(__name__)


class BlueprintGenerationError(RuntimeError):
    pass


class InvalidFacultyGuideError(ValueError):
    pass


def _attach_faculty_guide(project: Project) -> Project:
    faculty = getattr(project, "faculty", None)
    if faculty is not None:
        project.faculty_guide = {
            "id": faculty.id,
            "name": faculty.name,
            "email": faculty.email,
            "department": faculty.department,
        }
        if not project.guide_name:
            project.guide_name = faculty.name
    else:
        project.faculty_guide = None
    return project


def _with_milestone_tracking(
    blueprint: dict,
    duration_weeks: int,
    start_date: date | None = None,
) -> dict:
    planning = blueprint.get("planning", {})
    milestones = planning.get("weekly_milestones", [])
    start_date = start_date or date.today()
    for milestone in milestones:
        week = milestone.get("week_number", 1)
        milestone.setdefault("status", "pending")
        milestone.setdefault("progress", 0)
        milestone.setdefault(
            "expected_completion_date",
            (start_date + timedelta(weeks=week - 1, days=6)).isoformat(),
        )
    planning["total_duration_weeks"] = duration_weeks
    planning["weekly_milestones"] = milestones
    blueprint["planning"] = planning
    return blueprint


def create_project(db: Session, user: User, data: ProjectCreate) -> Project:
    try:
        resolved_guide_name = data.guide_name
        resolved_faculty_id = data.faculty_id
        if data.faculty_id is not None:
            faculty_user = user_repository.get_by_id(db, data.faculty_id)
            if faculty_user is None or faculty_user.role != "faculty":
                raise InvalidFacultyGuideError("Selected faculty guide does not exist or is not a registered faculty member.")
            resolved_guide_name = faculty_user.name

        student_skills = student_repository.get_skills(db, user.id)
        skills_list = [s.skill_name for s in student_skills]
        db.rollback()

        details = [
            data.title,
            data.description,
            f"Domain: {data.domain}" if data.domain else "",
            f"Department: {data.department}" if data.department else "",
            f"Technology stack: {data.technology_stack}" if data.technology_stack else "",
        ]
        full_idea = ". ".join(part for part in details if part).strip()
        try:
            bp_result = generate_blueprint(
                project_idea=full_idea,
                duration_weeks=data.duration_weeks,
                team_size=data.team_size,
                skills=skills_list,
            )
        except Exception as exc:
            logger.exception("AI blueprint generation failed for a new project")
            raise BlueprintGenerationError(
                "NEXTSTEP AI could not generate a blueprint. Please try again; no project was saved."
            ) from exc

        project = project_repository.create_project(
            db,
            student_id=user.id,
            title=data.title,
            description=data.description,
            domain=data.domain,
            department=data.department,
            technology_stack=data.technology_stack,
            duration_weeks=data.duration_weeks,
            team_size=data.team_size,
            faculty_id=resolved_faculty_id,
            guide_name=resolved_guide_name,
        )
        bp_result = _with_milestone_tracking(
            bp_result, data.duration_weeks, project.created_at.date()
        )
        blueprint_repository.upsert_blueprint(db, project.id, bp_result)
        db.commit()
        db.refresh(project)
        _attach_faculty_guide(project)
        logger.info("Project and AI blueprint saved for project %s", project.id)
        return project
    except Exception:
        db.rollback()
        raise


def list_projects(db: Session, user: User) -> list[Project]:
    projects = project_repository.list_by_student(db, user.id)
    for project in projects:
        _attach_faculty_guide(project)
        blueprint = blueprint_repository.get_by_project_id(db, project.id)
        milestones = (
            _with_milestone_tracking(
                {"planning": blueprint.planning},
                project.duration_weeks,
                project.created_at.date(),
            )["planning"]["weekly_milestones"]
            if blueprint else []
        )
        project.total_milestones = len(milestones)
        project.milestones_completed = sum(m.get("status") == "completed" for m in milestones)
        project.progress = (
            round(project.milestones_completed * 100 / project.total_milestones)
            if project.total_milestones else 0
        )
        pending = [m for m in milestones if m.get("status") != "completed"]
        project.delayed_milestones = sum(
            bool(m.get("expected_completion_date"))
            and m["expected_completion_date"] < date.today().isoformat()
            for m in pending
        )
        next_milestone = min(
            (m for m in pending if m.get("expected_completion_date")),
            key=lambda m: m["expected_completion_date"],
            default=None,
        )
        project.next_deadline = next_milestone.get("expected_completion_date") if next_milestone else None
        project.next_milestone = next_milestone.get("milestone_title") if next_milestone else None
    return projects


def get_project_blueprint(db: Session, user: User, project_id: uuid.UUID) -> dict | None:
    # Ensure project belongs to current student
    projects = project_repository.list_by_student(db, user.id)
    target = next((p for p in projects if p.id == project_id), None)
    if not target:
        return None

    bp = blueprint_repository.get_by_project_id(db, project_id)
    if not bp:
        return None

    result = {
        "project_id": bp.project_id,
        "feasibility": bp.feasibility,
        "scope": bp.scope,
        "technology": bp.technology,
        "planning": _with_milestone_tracking(
            {"planning": bp.planning}, target.duration_weeks, target.created_at.date()
        )["planning"],
        "risk": bp.risk,
        "quality_report": bp.quality_report,
        "created_at": bp.created_at,
    }
    return result


def trigger_project_blueprint(
    db: Session,
    user: User,
    project_id: uuid.UUID,
    duration_weeks: int | None = None,
    team_size: int | None = None,
) -> dict | None:
    projects = project_repository.list_by_student(db, user.id)
    project = next((p for p in projects if p.id == project_id), None)
    if not project:
        return None

    student_skills = student_repository.get_skills(db, user.id)
    skills_list = [s.skill_name for s in student_skills]

    full_idea = ". ".join(part for part in (
        project.title,
        project.description,
        f"Domain: {project.domain}" if project.domain else "",
        f"Department: {project.department}" if project.department else "",
        f"Technology stack: {project.technology_stack}" if project.technology_stack else "",
    ) if part).strip()
    requested_duration = duration_weeks or project.duration_weeks
    requested_team_size = team_size or project.team_size
    try:
        bp_result = generate_blueprint(
            project_idea=full_idea,
            duration_weeks=requested_duration,
            team_size=requested_team_size,
            skills=skills_list,
        )
    except Exception as exc:
        logger.exception("AI blueprint regeneration failed for project %s", project_id)
        raise BlueprintGenerationError(
            "NEXTSTEP AI could not regenerate this blueprint. Please try again."
        ) from exc

    try:
        bp_result = _with_milestone_tracking(bp_result, requested_duration)
        project.duration_weeks = requested_duration
        if team_size is not None:
            project.team_size = team_size
        bp = blueprint_repository.upsert_blueprint(db, project.id, bp_result)
        db.commit()
        db.refresh(bp)
    except Exception:
        db.rollback()
        raise

    result = {
        "project_id": bp.project_id,
        "feasibility": bp.feasibility,
        "scope": bp.scope,
        "technology": bp.technology,
        "planning": bp.planning,
        "risk": bp.risk,
        "quality_report": bp.quality_report,
        "created_at": bp.created_at,
    }
    return result


def preview_blueprint(data: BlueprintPreviewRequest) -> dict:
    blueprint = generate_blueprint(
        project_idea=data.idea,
        duration_weeks=data.duration_weeks,
        team_size=data.team_size,
        skills=data.skills,
    )
    return _with_milestone_tracking(blueprint, data.duration_weeks)


def update_milestone_status(
    db: Session,
    user: User,
    project_id: uuid.UUID,
    week_number: int,
    milestone_status: str,
) -> dict | None:
    project = next(
        (p for p in project_repository.list_by_student(db, user.id) if p.id == project_id),
        None,
    )
    if project is None:
        return None
    blueprint = blueprint_repository.get_by_project_id(db, project_id)
    if blueprint is None:
        return None
    planning = _with_milestone_tracking(
        {"planning": deepcopy(blueprint.planning)},
        project.duration_weeks,
        project.created_at.date(),
    )["planning"]
    milestone = next(
        (m for m in planning["weekly_milestones"] if m.get("week_number") == week_number),
        None,
    )
    if milestone is None:
        return None
    milestone["status"] = milestone_status
    milestone["progress"] = 100 if milestone_status == "completed" else 0
    blueprint.planning = planning
    all_milestones = planning["weekly_milestones"]
    project.status = (
        "completed"
        if all_milestones and all(m.get("status") == "completed" for m in all_milestones)
        else "submitted"
    )
    project.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(blueprint)
    return get_project_blueprint(db, user, project_id)


def _owned_blueprint(db: Session, user: User, project_id: uuid.UUID):
    project = next((item for item in project_repository.list_by_student(db, user.id)
                    if item.id == project_id), None)
    if project is None:
        return None, None
    blueprint = blueprint_repository.get_by_project_id(db, project_id)
    return project, blueprint


def _milestone_context(db: Session, project, blueprint) -> dict:
    reviews = review_repository.list_reviews_by_project(db, project.id)
    faculty_feedback = [
        {
            "week_number": r.week_number,
            "milestone_title": r.milestone_title,
            "faculty_name": r.faculty_name,
            "review_status": r.review_status,
            "review_comments": r.review_comments,
            "suggestions": r.suggestions,
            "technical_issues": r.technical_issues,
        }
        for r in reviews
    ]
    return {
        "project": {
            "title": project.title, "description": project.description,
            "domain": project.domain, "duration_weeks": project.duration_weeks,
            "team_size": project.team_size, "guide_name": project.guide_name,
        },
        "blueprint": {
            "feasibility": blueprint.feasibility, "scope": blueprint.scope,
            "technology": blueprint.technology, "planning": blueprint.planning,
            "risk": blueprint.risk,
        },
        "faculty_feedback": faculty_feedback,
    }


def submit_weekly_checkin(db: Session, user: User, project_id: uuid.UUID,
                          completed_this_week: list[str], blockers: list[str],
                          confidence: int) -> dict | None:
    from ai_engine.mentor.checkin_service import review_weekly_checkin
    project, blueprint = _owned_blueprint(db, user, project_id)
    if project is None or blueprint is None:
        return None
    context = _milestone_context(db, project, blueprint)
    result = review_weekly_checkin(context, completed_this_week, blockers, confidence)
    planning = deepcopy(blueprint.planning or {})
    checkins = list(planning.get("weekly_checkins", []))
    entry = {
        "completed_this_week": completed_this_week, "reported_blockers": blockers,
        "confidence": confidence, "review": result, "submitted_at": date.today().isoformat(),
    }
    checkins.append(entry)
    planning["weekly_checkins"] = checkins[-52:]
    blueprint.planning = planning
    project.updated_at = datetime.utcnow()
    db.commit()
    return entry


def update_project_progress(db: Session, user: User, project_id: uuid.UUID,
                            tasks: list[dict], new_constraints: dict | None = None) -> dict | None:
    from ai_engine.mentor.progress_analyzer import analyse_progress
    from ai_engine.workflows.plan_adjustment import propose_plan_adjustment
    project, blueprint = _owned_blueprint(db, user, project_id)
    if project is None or blueprint is None:
        return None
    planning = deepcopy(blueprint.planning or {})
    previous = list(planning.get("reported_tasks", []))
    # Keep the latest record for each task title; incoming records update prior status/details.
    by_title = {str(t.get("title")): t for t in previous if isinstance(t, dict) and t.get("title")}
    for task in tasks:
        if not isinstance(task, dict) or not task.get("title"):
            raise ValueError("Every progress task must include a title.")
        by_title[str(task["title"])] = task
    merged = list(by_title.values())
    progress = {"tasks": merged}
    analysis = analyse_progress(planning, progress)
    proposal = propose_plan_adjustment(planning, analysis, new_constraints)
    planning["reported_tasks"] = merged
    history = list(planning.get("progress_history", []))
    history.append({"date": date.today().isoformat(), "analysis": analysis, "proposal": proposal})
    planning["progress_history"] = history[-100:]
    # Proposal is intentionally stored separately and never applied automatically.
    planning["latest_progress_analysis"] = analysis
    planning["latest_plan_adjustment_proposal"] = proposal
    blueprint.planning = planning
    project.updated_at = datetime.utcnow()
    db.commit()
    return {"progress": progress, "analysis": analysis, "plan_adjustment_proposal": proposal,
            "changes_applied": False}


def create_project_document(db: Session, user: User, project_id: uuid.UUID,
                            document_type: str) -> dict | None:
    from ai_engine.documents.document_generator import generate_document
    project, blueprint = _owned_blueprint(db, user, project_id)
    if project is None or blueprint is None:
        return None
    planning = deepcopy(blueprint.planning or {})
    context = _milestone_context(db, project, blueprint)
    context.update({
        "reported_tasks": planning.get("reported_tasks", []),
        "weekly_checkins": planning.get("weekly_checkins", []),
        "latest_progress_analysis": planning.get("latest_progress_analysis"),
    })
    document = generate_document(document_type, context)
    documents = list(planning.get("generated_documents", []))
    stored = {**document, "generated_at": date.today().isoformat()}
    documents.append(stored)
    planning["generated_documents"] = documents[-30:]
    blueprint.planning = planning
    db.commit()
    return stored
