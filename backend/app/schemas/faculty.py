import uuid
from typing import Any
from pydantic import BaseModel, Field


class FacultyGuideOut(BaseModel):
    id: str
    name: str
    email: str
    department: str | None = None


class FacultySummaryRequest(BaseModel):
    project_ids: list[uuid.UUID] | None = Field(default=None, max_length=200)
    search: str | None = Field(default=None, max_length=200)
    department: str | None = Field(default=None, max_length=255)
    health_status: str | None = Field(default=None, max_length=64)
    guide_name: str | None = Field(default=None, max_length=255)


class FacultyProjectHealthItem(BaseModel):
    project_id: str
    project_title: str
    description: str | None = None
    student_id: str
    student_name: str | None = None
    student_email: str | None = None
    department: str | None = None
    domain: str | None = None
    faculty_id: str | None = None
    guide_name: str | None = None
    duration_weeks: int = 8
    team_size: int | None = None
    status: str = "submitted"
    has_blueprint: bool = False
    total_tasks: int = 0
    completed_tasks: int = 0
    in_progress_tasks: int = 0
    pending_tasks: int = 0
    overdue_tasks: int = 0
    completion_percentage: float = 0.0
    risk_level: str = "unknown"
    high_risk_count: int = 0
    latest_confidence: int | None = None
    checkin_count: int = 0
    latest_blockers: list[str] = Field(default_factory=list)
    health_score: int = 100
    health_status: str = "On track"
    health_reasons: list[str] = Field(default_factory=list)
    next_milestone: str | None = None
    next_deadline: str | None = None
    generated_documents_count: int = 0
    pending_review_count: int = 0
    needs_rereview_count: int = 0
    latest_review_status: str | None = None
    created_at: str | None = None
    updated_at: str | None = None


class FacultyPortfolioOverview(BaseModel):
    total_projects: int = 0
    total_assigned_projects: int = 0
    total_student_teams: int = 0
    projects_in_progress: int = 0
    projects_completed: int = 0
    projects_requiring_attention: int = 0
    pending_milestone_reviews: int = 0
    recent_student_updates: int = 0
    on_track_count: int = 0
    needs_attention_count: int = 0
    at_risk_count: int = 0
    average_completion: float = 0.0
    total_overdue_milestones: int = 0
    low_confidence_count: int = 0
    projects_without_blueprint: int = 0


class FacultyDashboardResponse(BaseModel):
    view_scope: str
    user_role: str
    overview: FacultyPortfolioOverview
    projects: list[FacultyProjectHealthItem] = Field(default_factory=list)
    recent_updates: list[dict[str, Any]] = Field(default_factory=list)
    available_departments: list[str] = Field(default_factory=list)
    available_guides: list[str] = Field(default_factory=list)
    latest_summary: dict[str, Any] | None = None
