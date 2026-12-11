import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


ReviewStatus = Literal["Approved", "Revision Required", "Rejected", "Under Review"]


class MilestoneReviewCreate(BaseModel):
    week_number: int = Field(ge=1, le=52)
    review_status: ReviewStatus
    review_comments: str = Field(min_length=2, max_length=4000)
    suggestions: str = Field(default="", max_length=4000)
    technical_issues: str = Field(default="", max_length=4000)

    @field_validator("review_comments", "suggestions", "technical_issues")
    @classmethod
    def clean_text(cls, value: str) -> str:
        return value.strip()


class MilestoneReviewUpdate(BaseModel):
    review_status: ReviewStatus
    review_comments: str = Field(min_length=2, max_length=4000)
    suggestions: str = Field(default="", max_length=4000)
    technical_issues: str = Field(default="", max_length=4000)

    @field_validator("review_comments", "suggestions", "technical_issues")
    @classmethod
    def clean_text(cls, value: str) -> str:
        return value.strip()


class StudentMilestoneResponseCreate(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    revised_work_notes: str | None = Field(default=None, max_length=4000)
    milestone_status: Literal["pending", "in_progress", "completed"] | None = None

    @field_validator("message")
    @classmethod
    def trim_message(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Response message cannot be empty.")
        return cleaned


class FacultyGuideReassignAttempt(BaseModel):
    faculty_id: uuid.UUID | None = None
    guide_name: str | None = None


class ReviewAuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    action: str
    previous_status: str | None = None
    new_status: str
    previous_comments: str | None = None
    new_comments: str
    previous_suggestions: str | None = None
    new_suggestions: str = ""
    previous_technical_issues: str | None = None
    new_technical_issues: str = ""
    changed_by_id: uuid.UUID
    changed_by_name: str
    changed_at: datetime


class ReviewMessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    review_id: uuid.UUID | None = None
    week_number: int
    sender_id: uuid.UUID
    sender_role: str
    sender_name: str
    message_type: str
    message: str
    revised_work_notes: str | None = None
    created_at: datetime


class MilestoneReviewOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    week_number: int
    milestone_title: str
    faculty_id: uuid.UUID
    faculty_name: str
    review_status: str
    review_comments: str
    suggestions: str
    technical_issues: str
    needs_faculty_rereview: bool
    submission_snapshot: dict[str, Any] | None = None
    created_at: datetime
    updated_at: datetime
    audit_logs: list[ReviewAuditLogOut] = Field(default_factory=list)


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    milestone_week: int | None = None
    review_id: uuid.UUID | None = None
    actor_name: str
    project_title: str
    notification_type: str
    message: str
    is_read: bool
    created_at: datetime
