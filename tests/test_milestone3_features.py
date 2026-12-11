"""Milestone 3 regression tests for progress tracking and request validation."""
import pytest
from ai_engine.mentor.progress_analyzer import (
    calculate_completion_percentage, calculate_progress_metrics,
)
from ai_engine.schemas import RiskResult, ProjectRisk
from backend.app.schemas.project import (
    WeeklyCheckinRequest, ProgressUpdateRequest, DocumentGenerationRequest,
)


def test_progress_metrics_include_overdue_and_completion():
    result = calculate_progress_metrics([
        {"title": "A", "status": "completed"},
        {"title": "B", "status": "in_progress", "due_date": "2000-01-01"},
        {"title": "C", "status": "pending"},
    ])
    assert result["total_tasks"] == 3
    assert result["completed_tasks"] == 1
    assert result["overdue_tasks"] == 1
    assert result["completion_percentage"] == pytest.approx(33.33)


def test_checkin_request_validates_confidence():
    assert WeeklyCheckinRequest(confidence=5).confidence == 5
    with pytest.raises(ValueError):
        WeeklyCheckinRequest(confidence=6)


def test_progress_update_and_document_request_validation():
    req = ProgressUpdateRequest(tasks=[{"title": "Prototype", "status": "in_progress"}])
    assert req.tasks[0]["title"] == "Prototype"
    assert DocumentGenerationRequest(document_type="synopsis").document_type == "synopsis"
    with pytest.raises(ValueError):
        DocumentGenerationRequest(document_type="slides")


def test_risk_agent_output_schema():
    result = RiskResult(risks=[ProjectRisk(
        risk="Dataset unavailable", likelihood="Medium", impact="High",
        mitigation="Identify a public dataset early.",
        contingency_plan="Use a documented synthetic sample for the prototype.",
    )])
    assert result.risks[0].impact == "High"
