"""Final end-to-end demonstration for NEXTSTEP AI (Milestones 1 through 4).

Runs cleanly with a live GEMINI_API_KEY or offline using built-in deterministic fallbacks.
Saves the complete demonstration report to output/final_demo_report.json.
"""
import json
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from ai_engine import service
from ai_engine.mentor import chat_service, checkin_service, progress_analyzer
from ai_engine.workflows import plan_adjustment
from ai_engine.documents import document_generator
from ai_engine import skill_assessment


def _call_or_fallback(fn, fallback_value):
    try:
        return fn()
    except Exception as exc:
        print(f"   [Note: live LLM unavailable ({type(exc).__name__}); using offline demo payload]")
        return fallback_value


def main():
    print("=" * 78)
    print("NEXTSTEP AI — COMPLETE LIFECYCLE DEMONSTRATION (MILESTONES 1–4)")
    print("=" * 78)

    idea = (
        "IoT-enabled Smart Campus Waste Segregation and Route Optimization system "
        "using computer vision, ultrasonic bin telemetry, and a faculty/admin dashboard."
    )
    skills = ["Python", "React", "FastAPI", "OpenCV"]

    # 1. Skill-fit Assessment (Milestone 1)
    print("\n[1/6] Student Skill-Fit Assessment...")
    skill_fit = _call_or_fallback(
        lambda: service.assess_skill_fit(idea, skills, experience_level="intermediate"),
        {
            "required_skills": ["Python", "FastAPI", "React", "OpenCV", "MQTT", "YOLOv8"],
            "skills_match": ["Python", "React", "FastAPI", "OpenCV"],
            "skill_gaps": [
                {"skill": "MQTT", "priority": "High", "learning_action": "Build Mosquitto pub/sub prototype"},
                {"skill": "YOLOv8", "priority": "Medium", "learning_action": "Fine-tune YOLOv8-Nano on TACO"},
            ],
            "recommended_learning_order": ["MQTT", "YOLOv8"],
            "realistic_scope_advice": "Start with 3 waste classes and simulated telemetry before field deployment.",
            "skills_are_self_reported": True,
        },
    )
    print(f"   Matched skills: {skill_fit['skills_match']}")
    print(f"   Recommended learning order: {skill_fit['recommended_learning_order']}")

    # 2. Multi-Agent Blueprint Generation (Milestone 2 + Risk Agent)
    print("\n[2/6] Multi-Agent LangGraph Blueprint Pipeline (8 Weeks)...")
    blueprint = service.generate_blueprint(
        project_idea=idea,
        duration_weeks=8,
        team_size=4,
        skills=skills,
    )
    print(f"   Title: {blueprint['feasibility']['project_title']}")
    print(f"   Feasibility: {blueprint['feasibility']['feasibility']} | Complexity: {blueprint['feasibility']['complexity']}")
    print(f"   Milestones: {len(blueprint['planning']['weekly_milestones'])} weeks | Risks: {len(blueprint['risk']['risks'])}")
    print(f"   Quality check valid={blueprint['quality_report']['valid']} score={blueprint['quality_report'].get('quality_score', 'N/A')}")

    # 3. Knowledge Base + Conversational Mentor (Milestone 3)
    print("\n[3/6] Local Knowledge Retrieval & Conversational Mentor...")
    kb = service.LocalKnowledgeBase()
    kb.add_text("campus_guidelines.md", "Campus bins use HC-SR04 sensors over MQTT with 15-minute offline SQLite buffering.")
    retrieved = kb.search("MQTT sensor buffering", top_k=2)
    mentor_reply = _call_or_fallback(
        lambda: service.chat_with_mentor(
            "How should we handle intermittent campus Wi-Fi on our smart bins?",
            project_context={"blueprint": blueprint},
            history=[],
            retrieved_context=retrieved,
        ),
        {
            "answer": "Buffer sensor readings locally in SQLite on the edge device and flush over MQTT when Wi-Fi reconnects.",
            "suggested_actions": ["Configure local SQLite queue", "Test 15-minute disconnect recovery"],
            "evidence_used": ["campus_guidelines.md"],
            "follow_up_question": "Have you selected ESP32 or Raspberry Pi for the bin controller?",
        },
    )
    print(f"   Mentor answer: {mentor_reply['answer']}")

    # 4. Weekly Check-in + Progress Analysis + Non-Destructive Plan Proposal (Milestone 3)
    print("\n[4/6] Weekly Check-In, Progress Metrics & Plan Revision Proposal...")
    checkin = _call_or_fallback(
        lambda: service.review_weekly_checkin(
            {"blueprint": blueprint},
            completed_this_week=["Set up FastAPI telemetry endpoint", "Collected 300 sample waste images"],
            blockers=["Waiting for waterproof sensor enclosures"],
            confidence=3,
        ),
        {
            "reflection": "Good Week 2 momentum on backend API and dataset collection.",
            "positive_progress": ["FastAPI telemetry endpoint operational"],
            "blockers": ["Waiting for waterproof sensor enclosures"],
            "next_week_priorities": ["Train baseline YOLOv8-Nano model", "Simulate MQTT payloads"],
            "support_needed": ["Lab approval for sensor enclosures"],
            "plan_adjustment_proposals": ["Test software pipeline with synthetic telemetry while enclosures arrive"],
            "mentor_escalation_recommended": False,
            "missing_information": [],
            "plan_changes_applied": False,
        },
    )
    tasks_snapshot = [
        {"title": "Telemetry API setup", "status": "completed"},
        {"title": "Dataset collection", "status": "completed"},
        {"title": "Sensor enclosure assembly", "status": "in_progress", "due_date": "2026-10-01"},
        {"title": "Edge YOLOv8 inference", "status": "pending"},
    ]
    progress = _call_or_fallback(
        lambda: service.analyse_progress(blueprint["planning"], {"tasks": tasks_snapshot}),
        {
            "summary": "2 of 4 tasks completed (50%); 1 task overdue due to hardware enclosure delay.",
            "delayed_tasks": ["Sensor enclosure assembly"],
            "blockers": ["Waiting for waterproof sensor enclosures"],
            "priorities": ["Proceed with edge YOLOv8 inference using simulated MQTT stream"],
            "schedule_adjustments": ["Move enclosure assembly to Week 4"],
            "reasoning": "Enclosure delivery missed its target date.",
            "questions_for_student": ["When are enclosures expected from lab stores?"],
            "metrics": progress_analyzer.calculate_progress_metrics(tasks_snapshot),
            "changes_applied": False,
        },
    )
    proposal = _call_or_fallback(
        lambda: service.propose_plan_adjustment(blueprint["planning"], progress, {"hardware_delay_weeks": 1}),
        {
            "revised_plan": blueprint["planning"],
            "changes": [{"item": "Week 3-4 swap", "reason": "Hardware delay", "impact": "Preserves schedule"}],
            "risks": ["Compressed hardware field test window"],
            "student_approval_required": True,
            "mentor_review_required": True,
            "applied": False,
        },
    )
    print(f"   Progress metrics: {progress['metrics']['completion_percentage']}% complete, {progress['metrics']['overdue_tasks']} overdue")
    print(f"   Plan proposal applied automatically? {proposal['applied']}")

    # 5. Evidence-Grounded Academic Document Generation (Milestone 3)
    print("\n[5/6] Generating Evidence-Grounded Progress Report...")
    document = _call_or_fallback(
        lambda: service.generate_document("progress_report", {
            "blueprint": blueprint,
            "reported_tasks": tasks_snapshot,
            "checkin": checkin,
            "progress": progress,
        }),
        {
            "title": "Smart Campus Waste Segregation — Progress Report",
            "document_type": "progress_report",
            "content_markdown": (
                "# Progress Report: Smart Campus Waste Segregation\n\n"
                "## Completed Work\n- Telemetry API setup\n- Dataset collection (300 images)\n\n"
                "## Blockers & Gaps\n- Waiting for waterproof sensor enclosures\n- [TODO: Final classification accuracy]"
            ),
            "missing_information": ["Final held-out classification accuracy"],
            "factual_claims_to_verify": [],
        },
    )
    print(f"   Document title: {document['title']}")

    # 6. Faculty Monitoring Dashboard Portfolio & Single-Project Summaries (Milestone 4)
    print("\n[6/6] Faculty Monitoring Dashboard Health & Portfolio Summary...")
    portfolio_records = [
        {
            "id": "team-1",
            "title": blueprint["feasibility"]["project_title"],
            "student_name": "Aarav & Team",
            "department": "Computer Science & Engineering (CSE)",
            "guide_name": "Prof. Meera",
            "tasks": [
                {"status": "completed", "is_overdue": False},
                {"status": "completed", "is_overdue": False},
                {"status": "in_progress", "is_overdue": True},
                {"status": "pending", "is_overdue": False},
            ],
            "risk_level": "medium",
            "high_risk_count": 1,
            "latest_confidence": 3,
            "checkin_count": 1,
            "latest_blockers": ["Waiting for waterproof sensor enclosures"],
        },
        {
            "id": "team-2",
            "title": "AI Medical Prescription OCR & Drug Interaction Checker",
            "student_name": "Diya & Team",
            "department": "Artificial Intelligence and Machine Learning (AIML)",
            "guide_name": "Prof. Rao",
            "tasks": [
                {"status": "completed", "is_overdue": False},
                {"status": "completed", "is_overdue": False},
                {"status": "completed", "is_overdue": False},
                {"status": "pending", "is_overdue": False},
            ],
            "risk_level": "low",
            "high_risk_count": 0,
            "latest_confidence": 5,
            "checkin_count": 3,
            "latest_blockers": [],
        },
    ]
    faculty_portfolio = service.summarize_faculty_portfolio(portfolio_records)
    single_brief = service.summarize_single_project_for_faculty(portfolio_records[0])
    print(f"   Portfolio summary ({faculty_portfolio['summary_source']}): {faculty_portfolio['portfolio_summary']}")
    print(f"   Projects requiring follow-up: {len(faculty_portfolio['attention_required'])}")
    print(f"   Team 1 health: {single_brief['health']['health_status']} (score {single_brief['health']['health_score']}/100)")

    out_dir = _ROOT / "output"
    out_dir.mkdir(exist_ok=True)
    report_path = out_dir / "final_demo_report.json"
    report = {
        "skill_fit": skill_fit,
        "blueprint": blueprint,
        "mentor_reply": mentor_reply,
        "checkin": checkin,
        "progress": progress,
        "plan_adjustment_proposal": proposal,
        "generated_document": document,
        "faculty_portfolio_summary": faculty_portfolio,
        "faculty_single_project_brief": single_brief,
    }
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print("\n" + "=" * 78)
    print(f"FINAL DEMO COMPLETE. Report saved to: {report_path.resolve()}")
    print("=" * 78)


if __name__ == "__main__":
    main()
