"""Milestone 4 end-to-end API tests: guide assignment, separate faculty auth/RBAC, reviews, notifications, two-way threads, and AI mentor integration."""
import os

os.environ.setdefault("DATABASE_URL", "sqlite+pysqlite:///:memory:")
os.environ.setdefault("SECRET_KEY", "test-secret-key-milestone4-minimum-32-bytes")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from ai_engine.documents import document_generator
from ai_engine.mentor import chat_service, checkin_service, faculty_summaries, progress_analyzer
from ai_engine.workflows import plan_adjustment
from app.database.session import Base, get_db
from app.main import app as fastapi_app
from app.models import (  # noqa: F401
    MilestoneReview,
    Notification,
    Project,
    ProjectBlueprint,
    ReviewAuditLog,
    ReviewMessage,
    StudentInterest,
    StudentProfile,
    StudentSkill,
    User,
)
from app.services import project_service


def _fake_blueprint(project_idea, duration_weeks, team_size, skills):
    return {
        "project_idea": project_idea,
        "duration_weeks": duration_weeks,
        "team_size": team_size,
        "feasibility": {"feasibility": "High", "complexity": "Intermediate", "reasoning": "Practical academic scope."},
        "scope": {"project_objective": "Deliver an evaluated prototype."},
        "technology": {"frontend": ["React"], "backend": ["FastAPI"], "reasoning": "Strong fit."},
        "planning": {
            "total_duration_weeks": duration_weeks,
            "phases": [
                {
                    "phase_name": "Build",
                    "start_week": 1,
                    "duration_weeks": duration_weeks,
                    "tasks": ["Implement"],
                    "deliverables": ["Prototype"],
                    "dependencies": [],
                }
            ],
            "weekly_milestones": [
                {
                    "week_number": week,
                    "milestone_title": f"Week {week} Deliverable",
                    "objectives": ["Advance prototype"],
                    "tasks": [f"Task {week}"],
                    "deliverables": [f"Deliverable {week}"],
                }
                for week in range(1, duration_weeks + 1)
            ],
        },
        "risk": {
            "risks": [
                {
                    "risk": "Dataset imbalance",
                    "likelihood": "Medium",
                    "impact": "High",
                    "mitigation": "Apply class weighting.",
                    "contingency_plan": "Use focal loss.",
                }
            ]
        },
        "quality_report": {"valid": True, "errors": [], "warnings": [], "warning_count": 0, "quality_score": 100},
    }


@pytest.fixture()
def client(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    fastapi_app.dependency_overrides[get_db] = override_get_db
    monkeypatch.setattr(project_service, "generate_blueprint", _fake_blueprint)

    monkeypatch.setattr(
        checkin_service,
        "generate_text",
        lambda _p: '{"reflection":"Solid start.","positive_progress":["Auth ready"],"blockers":["Dataset pending"],"next_week_priorities":["Load dataset"],"support_needed":["Faculty sample data"],"plan_adjustment_proposals":[],"mentor_escalation_recommended":true,"missing_information":[]}',
    )
    monkeypatch.setattr(
        progress_analyzer,
        "generate_text",
        lambda _p: '{"summary":"1 task completed, 1 pending.","delayed_tasks":[],"blockers":["Dataset pending"],"priorities":["Load dataset"],"schedule_adjustments":[],"reasoning":"On pace.","questions_for_student":[]}',
    )
    monkeypatch.setattr(
        plan_adjustment,
        "generate_text",
        lambda _p: '{"revised_plan":{"phases":[]},"changes":[{"item":"Week 2","reason":"Buffer","impact":"Low"}],"risks":[],"student_approval_required":true,"mentor_review_required":true}',
    )
    monkeypatch.setattr(
        document_generator,
        "generate_text",
        lambda _p: '{"title":"Academic Progress Report","document_type":"progress_report","content_markdown":"# Progress Report\\n\\nVerified tasks only.","missing_information":[],"factual_claims_to_verify":[]}',
    )
    monkeypatch.setattr(
        faculty_summaries,
        "generate_text",
        lambda _p: (_ for _ in ()).throw(RuntimeError("offline test mode")),
    )

    with TestClient(fastapi_app) as test_client:
        yield test_client
    fastapi_app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)


def _auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_faculty_auth_rbac_guide_assignment_reviews_notifications_and_ai_mentor(client, monkeypatch):
    # 1. Separate Faculty Registration & Login vs Student Registration & Login
    fac1_reg = client.post(
        "/api/auth/faculty/register",
        json={
            "name": "Dr. Meera Nair",
            "email": "meera@college.edu",
            "password": "password123",
            "department": "Computer Science & Engineering (CSE)",
        },
    )
    assert fac1_reg.status_code == 201
    fac1_user = fac1_reg.json()["user"]
    assert fac1_user["role"] == "faculty"
    assert fac1_user["department"] == "Computer Science & Engineering (CSE)"
    fac1_headers = _auth_header(fac1_reg.json()["access_token"])

    fac2_reg = client.post(
        "/api/auth/faculty/register",
        json={
            "name": "Prof. Arjun Rao",
            "email": "arjun@college.edu",
            "password": "password123",
            "department": "Artificial Intelligence and Machine Learning (AIML)",
        },
    )
    assert fac2_reg.status_code == 201
    fac2_user = fac2_reg.json()["user"]
    fac2_headers = _auth_header(fac2_reg.json()["access_token"])

    s1_reg = client.post(
        "/api/auth/register",
        json={"name": "Aarav Student", "email": "aarav@college.edu", "password": "password123"},
    )
    assert s1_reg.status_code == 201
    s1_headers = _auth_header(s1_reg.json()["access_token"])

    # Student cannot log into Faculty Portal; Faculty cannot log into Student Portal (when expected_role='student')
    assert client.post(
        "/api/auth/faculty/login",
        json={"email": "aarav@college.edu", "password": "password123"},
    ).status_code == 403
    assert client.post(
        "/api/auth/login",
        json={"email": "meera@college.edu", "password": "password123", "expected_role": "student"},
    ).status_code == 403
    assert client.post(
        "/api/auth/faculty/login",
        json={"email": "meera@college.edu", "password": "password123"},
    ).status_code == 200

    # 2. Student fetches registered faculty guides for dropdown
    guides_res = client.get("/api/faculty/guides", headers=s1_headers)
    assert guides_res.status_code == 200
    guides = guides_res.json()
    assert len(guides) == 2
    assert {g["email"] for g in guides} == {"meera@college.edu", "arjun@college.edu"}

    # Invalid faculty_id rejected
    bad_proj = client.post(
        "/api/projects",
        headers=s1_headers,
        json={
            "title": "Invalid Guide Test",
            "description": "Testing invalid faculty guide validation during creation.",
            "domain": "Testing",
            "department": "Computer Science & Engineering (CSE)",
            "technology_stack": "React, FastAPI",
            "duration_weeks": 4,
            "faculty_id": s1_reg.json()["user"]["id"],  # student ID, not faculty
        },
    )
    assert bad_proj.status_code == 422

    # 3. Student creates project assigned to Faculty 1 (Dr. Meera Nair)
    p1_res = client.post(
        "/api/projects",
        headers=s1_headers,
        json={
            "title": "Smart Campus Energy Monitor",
            "description": "Real-time energy monitoring and anomaly detection across campus buildings.",
            "domain": "IoT & Energy",
            "department": "Computer Science & Engineering (CSE)",
            "technology_stack": "React, FastAPI, MQTT",
            "duration_weeks": 4,
            "team_size": 3,
            "faculty_id": fac1_user["id"],
        },
    )
    assert p1_res.status_code == 201
    p1 = p1_res.json()
    assert p1["faculty_id"] == fac1_user["id"]
    assert p1["guide_name"] == "Dr. Meera Nair"
    assert p1["faculty_guide"]["email"] == "meera@college.edu"

    # Student cannot arbitrarily reassign guide
    assert client.patch(
        f"/api/projects/{p1['id']}/guide",
        headers=s1_headers,
        json={"faculty_id": fac2_user["id"]},
    ).status_code == 403

    # 4. RBAC Enforcement: Student blocked from faculty endpoints; Faculty 2 blocked from Faculty 1's project
    assert client.get("/api/faculty/dashboard", headers=s1_headers).status_code == 403
    assert client.post("/api/faculty/summary", headers=s1_headers, json={}).status_code == 403
    assert client.get(f"/api/faculty/projects/{p1['id']}", headers=s1_headers).status_code == 403
    assert client.post(
        f"/api/faculty/projects/{p1['id']}/reviews",
        headers=s1_headers,
        json={"week_number": 1, "review_status": "Approved", "review_comments": "Unauthorized"},
    ).status_code == 403

    # Faculty 2 sees 0 assigned projects and cannot access Faculty 1's project
    fac2_dash = client.get("/api/faculty/dashboard", headers=fac2_headers).json()
    assert fac2_dash["overview"]["total_assigned_projects"] == 0
    assert client.get(f"/api/faculty/projects/{p1['id']}", headers=fac2_headers).status_code == 403
    assert client.post(
        f"/api/faculty/projects/{p1['id']}/reviews",
        headers=fac2_headers,
        json={"week_number": 1, "review_status": "Approved", "review_comments": "Wrong faculty"},
    ).status_code == 403

    # 5. Student updates Milestone 1 -> Faculty 1 sees project & pending review
    assert client.patch(
        f"/api/projects/{p1['id']}/milestones/1",
        headers=s1_headers,
        json={"status": "completed"},
    ).status_code == 200

    fac1_dash = client.get("/api/faculty/dashboard", headers=fac1_headers).json()
    assert fac1_dash["overview"]["total_assigned_projects"] == 1
    assert fac1_dash["overview"]["pending_milestone_reviews"] == 1
    assert fac1_dash["projects"][0]["project_id"] == p1["id"]

    # 6. Faculty 1 submits a "Revision Required" review on Milestone 1 -> audit log + student notification
    rev1_res = client.post(
        f"/api/faculty/projects/{p1['id']}/reviews",
        headers=fac1_headers,
        json={
            "week_number": 1,
            "review_status": "Revision Required",
            "review_comments": "Improve model accuracy and complete testing before proceeding.",
            "suggestions": "Add k-fold cross validation and edge-case unit tests.",
            "technical_issues": "Validation split leaks training samples.",
        },
    )
    assert rev1_res.status_code == 201
    rev1 = rev1_res.json()
    assert rev1["review_status"] == "Revision Required"
    assert len(rev1["audit_logs"]) == 1
    assert rev1["audit_logs"][0]["action"] == "created"

    # Submitting exact same review again does NOT duplicate notifications
    client.post(
        f"/api/faculty/projects/{p1['id']}/reviews",
        headers=fac1_headers,
        json={
            "week_number": 1,
            "review_status": "Revision Required",
            "review_comments": "Improve model accuracy and complete testing before proceeding.",
            "suggestions": "Add k-fold cross validation and edge-case unit tests.",
            "technical_issues": "Validation split leaks training samples.",
        },
    )

    # 7. Student receives backend notification and marks it read
    notif_res = client.get("/api/notifications", headers=s1_headers)
    assert notif_res.status_code == 200
    notif_data = notif_res.json()
    assert notif_data["unread_count"] == 1
    assert len(notif_data["notifications"]) == 1
    notif_item = notif_data["notifications"][0]
    assert "requested revisions for Milestone 1" in notif_item["message"]
    assert notif_item["actor_name"] == "Dr. Meera Nair"
    assert notif_item["project_title"] == "Smart Campus Energy Monitor"

    assert client.patch(f"/api/notifications/{notif_item['id']}/read", headers=s1_headers).status_code == 200
    assert client.get("/api/notifications", headers=s1_headers).json()["unread_count"] == 0

    # 8. AI Mentor Integration: chat context includes faculty feedback
    captured_prompts = []

    def fake_chat_generate_text(prompt: str) -> str:
        captured_prompts.append(prompt)
        return (
            '{"answer":"Your faculty guide asked to improve model accuracy and complete testing before proceeding. Let us fix the validation split first.",'
            '"suggested_actions":["Fix cross-validation split","Add unit tests"],'
            '"evidence_used":["Faculty Milestone 1 Review"],'
            '"follow_up_question":"Would you like help setting up k-fold validation?"}'
        )

    monkeypatch.setattr(chat_service, "generate_text", fake_chat_generate_text)
    chat_res = client.post(
        f"/api/projects/{p1['id']}/chat",
        headers=s1_headers,
        json={"message": "What should I fix next?", "history": []},
    )
    assert chat_res.status_code == 200
    assert "Improve model accuracy and complete testing" in captured_prompts[0]
    assert "Revision Required" in captured_prompts[0]
    assert "Dr. Meera Nair" in captured_prompts[0]

    # 9. Student responds to faculty feedback & submits revised work -> faculty sees needs_faculty_rereview + notification
    resp_res = client.post(
        f"/api/projects/{p1['id']}/milestones/1/response",
        headers=s1_headers,
        json={
            "message": "Fixed validation split leakage and added unit tests.",
            "revised_work_notes": "Accuracy improved to 92.4% across 5 folds.",
        },
    )
    assert resp_res.status_code == 200
    assert resp_res.json()["message_type"] == "revised_submission"

    # Student checks reviews & sees needs_faculty_rereview=True and 2-way messages
    s1_reviews = client.get(f"/api/projects/{p1['id']}/reviews", headers=s1_headers).json()
    assert s1_reviews["reviews"][0]["needs_faculty_rereview"] is True
    assert len(s1_reviews["messages"]) == 2

    # Faculty 1 receives notification about student's revision
    fac_notifs = client.get("/api/notifications", headers=fac1_headers).json()
    assert fac_notifs["unread_count"] == 1
    assert "submitted revised work" in fac_notifs["notifications"][0]["message"]

    # 10. Faculty 1 updates review to Approved -> audit trail preserved & student notified
    upd_res = client.put(
        f"/api/faculty/reviews/{rev1['id']}",
        headers=fac1_headers,
        json={
            "review_status": "Approved",
            "review_comments": "Cross-validation fix verified. Milestone 1 approved.",
            "suggestions": "Proceed to Week 2.",
            "technical_issues": "",
        },
    )
    assert upd_res.status_code == 200
    updated_rev = upd_res.json()
    assert updated_rev["review_status"] == "Approved"
    assert updated_rev["needs_faculty_rereview"] is False
    assert len(updated_rev["audit_logs"]) == 2
    assert {log["action"] for log in updated_rev["audit_logs"]} == {"created", "updated"}

    s1_notifs_after = client.get("/api/notifications", headers=s1_headers).json()
    assert s1_notifs_after["unread_count"] == 1
    assert "has been approved" in s1_notifs_after["notifications"][0]["message"]

    # Faculty portfolio summary works cleanly
    summary_res = client.post("/api/faculty/summary", headers=fac1_headers, json={})
    assert summary_res.status_code == 200
    assert summary_res.json()["portfolio_summary"]
