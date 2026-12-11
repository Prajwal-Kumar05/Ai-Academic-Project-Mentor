import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.project import Project


def create_project(
    db: Session,
    student_id: uuid.UUID,
    title: str,
    description: str,
    domain: str | None = None,
    department: str | None = None,
    technology_stack: str | None = None,
    duration_weeks: int = 8,
    team_size: int | None = None,
    faculty_id: uuid.UUID | None = None,
    guide_name: str | None = None,
) -> Project:
    project = Project(
        student_id=student_id,
        title=title,
        description=description,
        domain=domain,
        department=department,
        technology_stack=technology_stack,
        duration_weeks=duration_weeks,
        team_size=team_size,
        faculty_id=faculty_id,
        guide_name=guide_name,
    )
    db.add(project)
    db.flush()
    return project


def list_by_student(db: Session, student_id: uuid.UUID) -> list[Project]:
    stmt = (
        select(Project)
        .options(joinedload(Project.faculty))
        .where(Project.student_id == student_id)
        .order_by(Project.created_at.desc())
    )
    return list(db.scalars(stmt).all())


def list_by_faculty(db: Session, faculty_id: uuid.UUID) -> list[Project]:
    stmt = (
        select(Project)
        .options(joinedload(Project.student), joinedload(Project.faculty))
        .where(Project.faculty_id == faculty_id)
        .order_by(Project.updated_at.desc(), Project.created_at.desc())
    )
    return list(db.scalars(stmt).all())


def list_all_with_students(db: Session) -> list[Project]:
    stmt = (
        select(Project)
        .options(joinedload(Project.student), joinedload(Project.faculty))
        .order_by(Project.created_at.desc())
    )
    return list(db.scalars(stmt).all())


def get_by_id_with_student(db: Session, project_id: uuid.UUID) -> Project | None:
    stmt = (
        select(Project)
        .options(joinedload(Project.student), joinedload(Project.faculty))
        .where(Project.id == project_id)
    )
    return db.scalar(stmt)