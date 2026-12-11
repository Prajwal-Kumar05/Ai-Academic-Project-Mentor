"""Add Milestone 4 faculty assignment, milestone reviews, audit trail, threads, and notifications.

Revision ID: 9c2d4a7e1f03
Revises: 5f41a6d9c2b0
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "9c2d4a7e1f03"
down_revision: Union[str, None] = "5f41a6d9c2b0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("users", sa.Column("department", sa.String(length=255), nullable=True))
    op.add_column("projects", sa.Column("faculty_id", sa.Uuid(as_uuid=True), nullable=True))
    op.add_column(
        "projects",
        sa.Column("updated_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
    )
    op.create_foreign_key(
        "fk_projects_faculty_id_users",
        "projects",
        "users",
        ["faculty_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_projects_faculty_id", "projects", ["faculty_id"])

    op.create_table(
        "milestone_reviews",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("project_id", sa.Uuid(as_uuid=True), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("week_number", sa.Integer(), nullable=False),
        sa.Column("milestone_title", sa.String(length=255), nullable=False),
        sa.Column("faculty_id", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("faculty_name", sa.String(length=150), nullable=False),
        sa.Column("review_status", sa.String(length=40), nullable=False),
        sa.Column("review_comments", sa.Text(), nullable=False),
        sa.Column("suggestions", sa.Text(), nullable=False, server_default=""),
        sa.Column("technical_issues", sa.Text(), nullable=False, server_default=""),
        sa.Column("needs_faculty_rereview", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("submission_snapshot", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
    )
    op.create_table(
        "review_audit_logs",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("review_id", sa.Uuid(as_uuid=True), sa.ForeignKey("milestone_reviews.id", ondelete="CASCADE"), nullable=False),
        sa.Column("action", sa.String(length=40), nullable=False),
        sa.Column("previous_status", sa.String(length=40), nullable=True),
        sa.Column("new_status", sa.String(length=40), nullable=False),
        sa.Column("previous_comments", sa.Text(), nullable=True),
        sa.Column("new_comments", sa.Text(), nullable=False),
        sa.Column("previous_suggestions", sa.Text(), nullable=True),
        sa.Column("new_suggestions", sa.Text(), nullable=False, server_default=""),
        sa.Column("previous_technical_issues", sa.Text(), nullable=True),
        sa.Column("new_technical_issues", sa.Text(), nullable=False, server_default=""),
        sa.Column("changed_by_id", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("changed_by_name", sa.String(length=150), nullable=False),
        sa.Column("changed_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
    )
    op.create_table(
        "review_messages",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("project_id", sa.Uuid(as_uuid=True), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("review_id", sa.Uuid(as_uuid=True), sa.ForeignKey("milestone_reviews.id", ondelete="CASCADE"), nullable=True),
        sa.Column("week_number", sa.Integer(), nullable=False),
        sa.Column("sender_id", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("sender_role", sa.String(length=20), nullable=False),
        sa.Column("sender_name", sa.String(length=150), nullable=False),
        sa.Column("message_type", sa.String(length=40), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("revised_work_notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
    )
    op.create_table(
        "notifications",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("user_id", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("project_id", sa.Uuid(as_uuid=True), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("milestone_week", sa.Integer(), nullable=True),
        sa.Column("review_id", sa.Uuid(as_uuid=True), sa.ForeignKey("milestone_reviews.id", ondelete="CASCADE"), nullable=True),
        sa.Column("actor_name", sa.String(length=150), nullable=False),
        sa.Column("project_title", sa.String(length=200), nullable=False),
        sa.Column("notification_type", sa.String(length=50), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("dedup_key", sa.String(length=255), nullable=False, unique=True),
        sa.Column("is_read", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
    )


def downgrade() -> None:
    op.drop_table("notifications")
    op.drop_table("review_messages")
    op.drop_table("review_audit_logs")
    op.drop_table("milestone_reviews")
    op.drop_index("ix_projects_faculty_id", table_name="projects")
    op.drop_constraint("fk_projects_faculty_id_users", "projects", type_="foreignkey")
    op.drop_column("projects", "updated_at")
    op.drop_column("projects", "faculty_id")
    op.drop_column("users", "department")
