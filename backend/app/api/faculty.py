import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_faculty
from app.database.session import get_db
from app.models.user import User
from app.schemas.faculty import FacultyDashboardResponse, FacultyGuideOut, FacultySummaryRequest
from app.schemas.review import MilestoneReviewCreate, MilestoneReviewUpdate
from app.services import faculty_service, review_service

router = APIRouter(prefix="/api/faculty", tags=["faculty"])


@router.get("/guides", response_model=list[FacultyGuideOut])
def list_registered_faculty_guides(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return faculty_service.list_faculty_guides(db)


@router.get("/dashboard", response_model=FacultyDashboardResponse)
def get_faculty_dashboard(
    search: str | None = None,
    department: str | None = None,
    health_status: str | None = None,
    guide_name: str | None = None,
    sort_by: str = "updated_desc",
    db: Session = Depends(get_db),
    current_user: User = Depends(require_faculty),
):
    return faculty_service.get_faculty_dashboard(
        db,
        current_user,
        search=search,
        department=department,
        health_status=health_status,
        guide_name=guide_name,
        sort_by=sort_by,
    )


@router.post("/summary")
def generate_faculty_summary(
    data: FacultySummaryRequest | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_faculty),
):
    payload = data or FacultySummaryRequest()
    return faculty_service.generate_faculty_portfolio_summary(
        db,
        current_user,
        project_ids=payload.project_ids,
        search=payload.search,
        department=payload.department,
        health_status=payload.health_status,
        guide_name=payload.guide_name,
    )


@router.get("/projects/{project_id}")
def get_faculty_project_detail(
    project_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_faculty),
):
    try:
        detail = faculty_service.get_faculty_project_detail(db, current_user, project_id)
    except faculty_service.FacultyAuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    if detail is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found.",
        )
    return detail


@router.post("/projects/{project_id}/summary")
def generate_faculty_project_summary(
    project_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_faculty),
):
    try:
        summary = faculty_service.generate_faculty_project_summary(db, current_user, project_id)
    except faculty_service.FacultyAuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    if summary is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found.",
        )
    return summary


@router.post("/projects/{project_id}/reviews", status_code=status.HTTP_201_CREATED)
def submit_project_milestone_review(
    project_id: uuid.UUID,
    data: MilestoneReviewCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_faculty),
):
    try:
        return review_service.submit_faculty_review(db, current_user, project_id, data)
    except review_service.ReviewNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except review_service.ReviewAuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except review_service.ReviewValidationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.put("/reviews/{review_id}")
def update_project_milestone_review(
    review_id: uuid.UUID,
    data: MilestoneReviewUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_faculty),
):
    try:
        return review_service.update_faculty_review(db, current_user, review_id, data)
    except review_service.ReviewNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except review_service.ReviewAuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except review_service.ReviewValidationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
