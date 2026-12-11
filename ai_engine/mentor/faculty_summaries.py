"""Faculty monitoring summaries from supplied project records."""
import json
import logging
from ai_engine.llm_client import generate_text
from ai_engine.agents.common import extract_json

logger = logging.getLogger(__name__)

_COMPLETED_STATUSES = {"completed", "complete", "done"}
_IN_PROGRESS_STATUSES = {"in_progress", "in-progress", "ongoing"}


def calculate_project_health(project: dict) -> dict:
    """Compute deterministic project health indicators from supplied project/task data."""
    if not isinstance(project, dict):
        project = {}
    tasks = project.get("tasks", [])
    if not isinstance(tasks, list):
        tasks = []

    total = len(tasks)
    completed = sum(
        1
        for t in tasks
        if isinstance(t, dict) and str(t.get("status", "")).lower() in _COMPLETED_STATUSES
    )
    in_progress = sum(
        1
        for t in tasks
        if isinstance(t, dict) and str(t.get("status", "")).lower() in _IN_PROGRESS_STATUSES
    )
    pending = max(total - completed - in_progress, 0)
    overdue = sum(
        1
        for t in tasks
        if isinstance(t, dict)
        and t.get("is_overdue")
        and str(t.get("status", "")).lower() not in _COMPLETED_STATUSES
    )
    pct = round(completed * 100 / total, 2) if total else 0.0
    explicit_risks = str(project.get("risk_level", "unknown")).lower()
    high_risk_count = int(project.get("high_risk_count") or 0)
    latest_confidence = project.get("latest_confidence")
    checkin_count = int(project.get("checkin_count") or 0)

    reasons: list[str] = []
    if overdue > 0:
        reasons.append(f"{overdue} overdue milestone(s) or task(s)")
    if explicit_risks in {"high", "critical"} or high_risk_count >= 2:
        reasons.append(f"Elevated project risk level ({explicit_risks})")
    if latest_confidence is not None and isinstance(latest_confidence, (int, float)) and latest_confidence <= 2:
        reasons.append(f"Low student check-in confidence ({latest_confidence}/5)")

    if overdue > 0 or explicit_risks in {"high", "critical"} or (
        latest_confidence is not None and isinstance(latest_confidence, (int, float)) and latest_confidence <= 2
    ):
        health = "At risk"
    elif (pct < 40 and total > 0) or (high_risk_count >= 2 and pct < 50):
        health = "Needs attention"
        if pct < 40 and total > 0:
            reasons.append(f"Low completion ({pct}%) across {total} planned tasks")
        if high_risk_count >= 2 and pct < 50:
            reasons.append(f"{high_risk_count} high-impact risks flagged while completion is under 50%")
    else:
        health = "On track"
        if total > 0:
            reasons.append(f"Steady execution ({completed}/{total} completed, 0 overdue)")
        else:
            reasons.append("Project initialized; awaiting milestone breakdown")

    score = 100
    if total > 0:
        score = round(45 + (pct * 0.55))
    score -= min(overdue * 18, 45)
    if explicit_risks in {"high", "critical"}:
        score -= 15
    elif high_risk_count == 1:
        score -= 6
    if latest_confidence is not None and isinstance(latest_confidence, (int, float)) and latest_confidence <= 2:
        score -= 12
    health_score = max(5, min(100, score))

    return {
        "project_id": project.get("id"),
        "project_title": project.get("title") or project.get("name") or "Untitled project",
        "student_name": project.get("student_name"),
        "department": project.get("department"),
        "guide_name": project.get("guide_name"),
        "total_tasks": total,
        "completed_tasks": completed,
        "in_progress_tasks": in_progress,
        "pending_tasks": pending,
        "overdue_tasks": overdue,
        "completion_percentage": pct,
        "risk_level": explicit_risks,
        "high_risk_count": high_risk_count,
        "latest_confidence": latest_confidence,
        "checkin_count": checkin_count,
        "health_score": health_score,
        "health_status": health,
        "health_reasons": reasons,
    }


def _compact_project_record(project: dict) -> dict:
    return {
        "id": project.get("id"),
        "title": project.get("title") or project.get("name") or "Untitled project",
        "student_name": project.get("student_name"),
        "department": project.get("department"),
        "guide_name": project.get("guide_name"),
        "risk_level": project.get("risk_level", "unknown"),
        "high_risk_count": project.get("high_risk_count", 0),
        "latest_confidence": project.get("latest_confidence"),
        "checkin_count": project.get("checkin_count", 0),
        "latest_blockers": (project.get("latest_blockers") or [])[:5],
        "has_blueprint": project.get("has_blueprint", True),
        "duration_weeks": project.get("duration_weeks"),
    }


def _deterministic_portfolio_summary(health: list[dict], projects: list[dict]) -> dict:
    total = len(health)
    at_risk = [h for h in health if h["health_status"] == "At risk"]
    attention = [h for h in health if h["health_status"] == "Needs attention"]
    on_track = [h for h in health if h["health_status"] == "On track"]
    avg_pct = round(sum(h["completion_percentage"] for h in health) / total, 1) if total else 0.0

    summary_parts = [
        f"Monitoring {total} student project(s) with an average completion rate of {avg_pct}%.",
        f"Health breakdown: {len(on_track)} on track, {len(attention)} needing attention, and {len(at_risk)} at risk.",
    ]
    if at_risk:
        titles = ", ".join(h["project_title"] for h in at_risk[:3])
        summary_parts.append(f"Immediate mentor check-in recommended for at-risk project(s): {titles}.")

    by_id = {p.get("id"): p for p in projects if isinstance(p, dict)}
    attention_required = []
    for item in at_risk + attention:
        raw = by_id.get(item["project_id"], {})
        blockers = raw.get("latest_blockers") or []
        reasons = list(item.get("health_reasons") or [])
        if blockers:
            reasons.append(f"Reported blockers: {', '.join(str(b) for b in blockers[:2])}")
        reason_text = "; ".join(reasons) if reasons else f"Status is {item['health_status']} ({item['completion_percentage']}% complete)."
        if item["overdue_tasks"] > 0:
            follow_up = "Review overdue milestones with the student team and agree on catch-up deliverables or a plan adjustment."
        elif blockers:
            follow_up = f"Help unblock reported issue(s) ({blockers[0]}) and verify next-week priorities."
        else:
            follow_up = "Schedule a brief checkpoint to confirm scope clarity and weekly task momentum."
        attention_required.append({
            "project_id": item["project_id"],
            "project_title": item["project_title"],
            "reason": reason_text,
            "suggested_follow_up": follow_up,
        })

    project_summaries = []
    for item in health:
        raw = by_id.get(item["project_id"], {})
        blockers = raw.get("latest_blockers") or []
        note = (
            f"{item['project_title']}: {item['health_status']} ({item['completion_percentage']}% complete, "
            f"{item['completed_tasks']}/{item['total_tasks']} tasks done, {item['overdue_tasks']} overdue)."
        )
        if blockers:
            note += f" Active blocker: {blockers[0]}."
        project_summaries.append({
            "project_id": item["project_id"],
            "project_title": item["project_title"],
            "health_status": item["health_status"],
            "mentor_brief": note,
        })

    limitations = []
    if any(h["total_tasks"] == 0 for h in health):
        limitations.append("One or more projects have no recorded tasks or milestones yet.")
    if any(h["checkin_count"] == 0 for h in health):
        limitations.append("Some projects have not submitted weekly student check-ins.")
    limitations.append("Summary generated deterministically from recorded metrics (live LLM summary unavailable).")

    return {
        "portfolio_summary": " ".join(summary_parts),
        "attention_required": attention_required,
        "project_summaries": project_summaries,
        "limitations": limitations,
        "project_health": health,
        "summary_source": "deterministic_fallback",
    }


def summarize_faculty_portfolio(projects: list[dict]) -> dict:
    if not isinstance(projects, list):
        raise ValueError("projects must be a list.")
    valid_projects = [p for p in projects if isinstance(p, dict)]
    health = [calculate_project_health(p) for p in valid_projects]
    if not health:
        return {
            "portfolio_summary": "No project records were supplied.",
            "project_health": [],
            "attention_required": [],
            "project_summaries": [],
            "limitations": ["No data supplied"],
            "summary_source": "deterministic",
        }

    compact_records = [_compact_project_record(p) for p in valid_projects]
    prompt = f"""Prepare a concise, evidence-grounded faculty monitoring portfolio summary based ONLY on these records.
Do not invent student names, dates, causes, metrics, or accomplishments not present in the data.
Highlight projects that need attention and suggest neutral, actionable mentor follow-ups.
Return JSON only with:
- portfolio_summary (string)
- attention_required (array of objects with project_id, project_title, reason, suggested_follow_up)
- project_summaries (array of objects with project_id, project_title, health_status, mentor_brief)
- limitations (array of strings)

Computed project health: {json.dumps(health, ensure_ascii=False, default=str)}
Project context records: {json.dumps(compact_records, ensure_ascii=False, default=str)}"""

    try:
        result = extract_json(generate_text(prompt))
        if not isinstance(result.get("portfolio_summary"), str) or not result["portfolio_summary"].strip():
            raise ValueError("Missing portfolio_summary.")
        result.setdefault("attention_required", [])
        result.setdefault("project_summaries", [])
        result.setdefault("limitations", [])
        result["project_health"] = health
        result["summary_source"] = "ai"
        return result
    except Exception as exc:
        logger.warning("Faculty portfolio LLM summary unavailable (%s); using deterministic summary.", exc)
        return _deterministic_portfolio_summary(health, valid_projects)


def summarize_single_project_for_faculty(project: dict) -> dict:
    """Generate a mentor-facing health brief for an individual student project."""
    if not isinstance(project, dict):
        raise ValueError("project must be a dictionary.")
    health = calculate_project_health(project)
    compact = _compact_project_record(project)

    prompt = f"""Act as an academic project faculty advisor assistant.
Summarize this single student project for passive faculty monitoring using ONLY the supplied facts.
Do not fabricate dates, grades, citations, or unrecorded progress.
Return JSON only with:
- executive_summary (string)
- strengths (array of strings)
- concerns (array of strings)
- recommended_mentor_actions (array of strings)
- limitations (array of strings)

Computed health: {json.dumps(health, ensure_ascii=False, default=str)}
Project record: {json.dumps(compact, ensure_ascii=False, default=str)}"""

    try:
        result = extract_json(generate_text(prompt))
        if not isinstance(result.get("executive_summary"), str) or not result["executive_summary"].strip():
            raise ValueError("Missing executive_summary.")
        return {
            "project_id": health["project_id"],
            "project_title": health["project_title"],
            "health": health,
            "executive_summary": result["executive_summary"],
            "strengths": result.get("strengths", []),
            "concerns": result.get("concerns", []),
            "recommended_mentor_actions": result.get("recommended_mentor_actions", []),
            "limitations": result.get("limitations", []),
            "summary_source": "ai",
        }
    except Exception as exc:
        logger.warning("Single-project faculty LLM summary unavailable (%s); using deterministic brief.", exc)
        strengths = []
        concerns = list(health.get("health_reasons") or [])
        actions = []
        if health["completed_tasks"] > 0:
            strengths.append(f"{health['completed_tasks']} of {health['total_tasks']} milestones/tasks completed ({health['completion_percentage']}%).")
        if health["checkin_count"] > 0:
            strengths.append(f"{health['checkin_count']} weekly check-in(s) logged.")
        if not strengths:
            strengths.append("Project structure initialized and ready for milestone execution.")

        blockers = project.get("latest_blockers") or []
        if blockers:
            concerns.append(f"Latest reported blocker(s): {', '.join(str(b) for b in blockers[:3])}")
        if health["overdue_tasks"] > 0:
            actions.append("Follow up on overdue milestones and review whether a plan adjustment proposal is warranted.")
        if blockers:
            actions.append("Provide technical guidance or resource access for reported blocker(s).")
        if not actions:
            actions.append("Continue passive weekly monitoring; project metrics indicate healthy momentum.")

        summary = (
            f"{health['project_title']} is currently {health['health_status']} "
            f"(health score {health['health_score']}/100, {health['completion_percentage']}% complete, "
            f"{health['overdue_tasks']} overdue)."
        )
        return {
            "project_id": health["project_id"],
            "project_title": health["project_title"],
            "health": health,
            "executive_summary": summary,
            "strengths": strengths,
            "concerns": concerns if health["health_status"] != "On track" else [],
            "recommended_mentor_actions": actions,
            "limitations": ["Generated deterministically from stored project milestones, risks, and check-ins."],
            "summary_source": "deterministic_fallback",
        }
