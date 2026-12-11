"""Milestone 4 end-to-end tests across all AI agents, reliability layers, and faculty summaries."""
import json
import pytest

from ai_engine import service
from ai_engine.agents import common as agent_common
from ai_engine.mentor import faculty_summaries
from ai_engine.schemas import ProjectRisk, RiskResult


def test_extract_json_repairs_trailing_commas_and_code_fences():
    raw = 'Here is the JSON:\n```json\n{"risks": [{"risk": "Delay", "mitigation": "Buffer",}],}\n```'
    parsed = agent_common.extract_json(raw)
    assert parsed == {"risks": [{"risk": "Delay", "mitigation": "Buffer"}]}


def test_generate_structured_repairs_invalid_output_once(monkeypatch):
    calls = []

    def fake_generate_text(prompt: str) -> str:
        calls.append(prompt)
        if len(calls) == 1:
            # Missing required fields on first attempt
            return '{"risks": [{"risk": "API timeout"}]}'
        return json.dumps({
            "risks": [
                {
                    "risk": "API timeout",
                    "likelihood": "Medium",
                    "impact": "High",
                    "mitigation": "Add bounded exponential backoff retries.",
                    "contingency_plan": "Use deterministic heuristic fallback.",
                }
            ]
        })

    monkeypatch.setattr(agent_common, "generate_text", fake_generate_text)
    result = agent_common.generate_structured("Analyze risks", RiskResult, max_repairs=1)
    assert len(calls) == 2
    assert "Validation error" in calls[1]
    assert isinstance(result, RiskResult)
    assert isinstance(result.risks[0], ProjectRisk)
    assert result.risks[0].impact == "High"


def test_faculty_health_and_portfolio_summary_deterministic_fallback(monkeypatch):
    monkeypatch.setattr(
        faculty_summaries,
        "generate_text",
        lambda _prompt: (_ for _ in ()).throw(RuntimeError("No API key configured")),
    )
    projects = [
        {
            "id": "p1",
            "title": "Smart Attendance System",
            "student_name": "Aarav",
            "department": "CSE",
            "tasks": [
                {"status": "completed"},
                {"status": "completed"},
                {"status": "pending", "is_overdue": False},
            ],
            "risk_level": "low",
            "latest_confidence": 4,
            "checkin_count": 2,
        },
        {
            "id": "p2",
            "title": "Autonomous Drone Navigation",
            "student_name": "Diya",
            "department": "AIML",
            "tasks": [
                {"status": "completed"},
                {"status": "pending", "is_overdue": True},
                {"status": "pending", "is_overdue": False},
            ],
            "risk_level": "high",
            "high_risk_count": 2,
            "latest_confidence": 2,
            "checkin_count": 1,
            "latest_blockers": ["Waiting for Jetson GPU hardware"],
        },
    ]
    summary = service.summarize_faculty_portfolio(projects)
    assert summary["summary_source"] == "deterministic_fallback"
    assert len(summary["project_health"]) == 2
    by_id = {item["project_id"]: item for item in summary["project_health"]}
    assert by_id["p1"]["health_status"] == "On track"
    assert by_id["p2"]["health_status"] == "At risk"
    assert any(item["project_id"] == "p2" for item in summary["attention_required"])

    single = service.summarize_single_project_for_faculty(projects[1])
    assert single["project_id"] == "p2"
    assert single["health"]["health_status"] == "At risk"
    assert single["recommended_mentor_actions"]


def test_faculty_portfolio_summary_uses_live_ai_response(monkeypatch):
    monkeypatch.setattr(
        faculty_summaries,
        "generate_text",
        lambda _prompt: json.dumps({
            "portfolio_summary": "1 of 2 projects is on track; 1 project is at risk due to overdue tasks.",
            "attention_required": [
                {
                    "project_id": "p2",
                    "project_title": "Autonomous Drone Navigation",
                    "reason": "1 overdue task",
                    "suggested_follow_up": "Review milestone timeline with student team.",
                }
            ],
            "project_summaries": [
                {
                    "project_id": "p1",
                    "project_title": "Smart Attendance System",
                    "health_status": "On track",
                    "mentor_brief": "Steady completion.",
                }
            ],
            "limitations": [],
        }),
    )
    summary = service.summarize_faculty_portfolio([
        {"id": "p1", "title": "Smart Attendance System", "tasks": [{"status": "completed"}]},
        {"id": "p2", "title": "Autonomous Drone Navigation", "tasks": [{"status": "pending", "is_overdue": True}]},
    ])
    assert summary["summary_source"] == "ai"
    assert "at risk" in summary["portfolio_summary"].lower()
    assert summary["attention_required"][0]["project_id"] == "p2"


def test_end_to_end_full_lifecycle_all_agents_and_workflows(monkeypatch):
    """Simulate a full student-to-faculty academic lifecycle across all 8 platform modules."""
    from ai_engine import skill_assessment
    from ai_engine.mentor import chat_service, checkin_service, progress_analyzer
    from ai_engine.workflows import plan_adjustment
    from ai_engine.documents import document_generator

    monkeypatch.setattr(
        skill_assessment,
        "generate_text",
        lambda _prompt: json.dumps({
            "required_skills": ["Python", "FastAPI", "React", "PyTorch"],
            "skills_match": ["Python", "React"],
            "skill_gaps": [
                {"skill": "PyTorch", "priority": "High", "learning_action": "Complete image classification tutorial"}
            ],
            "recommended_learning_order": ["FastAPI", "PyTorch"],
            "realistic_scope_advice": "Focus on a clean single-camera prototype first.",
        }),
    )
    skill_fit = service.assess_skill_fit(
        "Smart Campus Waste Segregation", ["Python", "React"], experience_level="intermediate"
    )
    assert skill_fit["skills_are_self_reported"] is True
    assert "PyTorch" in skill_fit["recommended_learning_order"]

    # Multi-agent blueprint pipeline (Feasibility -> Scope -> Tech -> Planning -> Risk -> Quality)
    blueprint = service.generate_blueprint(
        project_idea="Smart Campus Waste Segregation using Computer Vision and IoT Bins",
        duration_weeks=6,
        team_size=3,
        skills=["Python", "React", "OpenCV"],
    )
    assert blueprint["quality_report"]["valid"] is True
    assert blueprint["quality_report"]["quality_score"] >= 80
    assert len(blueprint["planning"]["weekly_milestones"]) == 6
    assert len(blueprint["risk"]["risks"]) > 0

    # Knowledge retrieval + conversational mentor
    kb = service.LocalKnowledgeBase()
    kb.add_text("lab_notes.md", "TACO dataset contains labeled urban waste images for classification training.")
    retrieved = kb.search("waste classification dataset", top_k=2)
    assert len(retrieved) == 1

    captured_chat_prompts = []

    def fake_chat_text(prompt: str) -> str:
        captured_chat_prompts.append(prompt)
        return json.dumps({
            "answer": "Start Week 1 by preparing the TACO dataset baseline referenced in lab_notes.md and addressing your faculty guide's testing feedback.",
            "suggested_actions": ["Download TACO sample subset", "Add model evaluation tests"],
            "evidence_used": ["lab_notes.md", "Faculty Milestone 1 Review"],
            "follow_up_question": "Do you have GPU access for training?",
        })

    monkeypatch.setattr(chat_service, "generate_text", fake_chat_text)
    reply = service.chat_with_mentor(
        "What dataset should we use first?",
        project_context={
            "blueprint": blueprint,
            "faculty_feedback": [
                {
                    "week_number": 1,
                    "review_status": "Revision Required",
                    "review_comments": "Improve model accuracy and complete testing before proceeding.",
                }
            ],
        },
        history=[{"role": "user", "content": "Hi mentor"}],
        retrieved_context=retrieved,
    )
    assert "TACO" in reply["answer"]
    assert "Improve model accuracy and complete testing" in captured_chat_prompts[0]
    assert "Never override or contradict the faculty guide" in captured_chat_prompts[0]
    assert reply["evidence_used"] == ["lab_notes.md", "Faculty Milestone 1 Review"]

    # Weekly check-in coach
    monkeypatch.setattr(
        checkin_service,
        "generate_text",
        lambda _prompt: json.dumps({
            "reflection": "Good setup progress in Week 1.",
            "positive_progress": ["Environment and dataset loader ready"],
            "blockers": ["Low-light test images needed"],
            "next_week_priorities": ["Train baseline classifier"],
            "support_needed": ["Camera module access"],
            "plan_adjustment_proposals": ["Add lighting augmentation step"],
            "mentor_escalation_recommended": False,
            "missing_information": [],
        }),
    )
    checkin = service.review_weekly_checkin(
        {"blueprint": blueprint},
        completed_this_week=["Environment and dataset loader ready"],
        blockers=["Low-light test images needed"],
        confidence=4,
    )
    assert checkin["plan_changes_applied"] is False

    # Progress analysis & plan adjustment proposal
    monkeypatch.setattr(
        progress_analyzer,
        "generate_text",
        lambda _prompt: json.dumps({
            "summary": "1 of 2 tasks completed; 1 task overdue.",
            "delayed_tasks": ["Baseline training"],
            "blockers": ["Low-light test images needed"],
            "priorities": ["Finish baseline training"],
            "schedule_adjustments": ["Shift UI integration by 2 days"],
            "reasoning": "Baseline training missed its target date.",
            "questions_for_student": ["Can you use data augmentation?"],
        }),
    )
    progress = service.analyse_progress(
        blueprint["planning"],
        {
            "tasks": [
                {"title": "Dataset loader", "status": "completed"},
                {"title": "Baseline training", "status": "in_progress", "due_date": "2020-01-01"},
            ]
        },
    )
    assert progress["metrics"]["overdue_tasks"] == 1
    assert progress["changes_applied"] is False

    monkeypatch.setattr(
        plan_adjustment,
        "generate_text",
        lambda _prompt: json.dumps({
            "revised_plan": blueprint["planning"],
            "changes": [{"item": "Week 3", "reason": "Buffer for training", "impact": "Low"}],
            "risks": ["Tighter QA window"],
            "student_approval_required": True,
            "mentor_review_required": True,
        }),
    )
    proposal = service.propose_plan_adjustment(blueprint["planning"], progress)
    assert proposal["applied"] is False

    # Academic document generation (all 3 types)
    for doc_type in ("synopsis", "methodology", "progress_report"):
        monkeypatch.setattr(
            document_generator,
            "generate_text",
            lambda _prompt, dtype=doc_type: json.dumps({
                "title": f"Smart Campus Waste Segregation — {dtype}",
                "document_type": dtype,
                "content_markdown": f"# {dtype}\n\nGrounded content [TODO: add final accuracy].",
                "missing_information": ["Final test metrics"],
                "factual_claims_to_verify": [],
            }),
        )
        doc = service.generate_document(doc_type, {"blueprint": blueprint, "progress": progress})
        assert doc["document_type"] == doc_type
        assert "[TODO" in doc["content_markdown"]

    # Faculty portfolio monitoring
    monkeypatch.setattr(
        faculty_summaries,
        "generate_text",
        lambda _prompt: (_ for _ in ()).throw(RuntimeError("offline")),
    )
    faculty_report = service.summarize_faculty_portfolio([
        {
            "id": "proj-1",
            "title": "Smart Campus Waste Segregation",
            "student_name": "Test Student",
            "tasks": [
                {"status": "completed"},
                {"status": "in_progress", "is_overdue": True},
            ],
            "risk_level": "medium",
            "latest_confidence": 4,
            "checkin_count": 1,
            "latest_blockers": ["Low-light test images needed"],
        }
    ])
    assert faculty_report["project_health"][0]["health_status"] == "At risk"
    assert len(faculty_report["attention_required"]) == 1
