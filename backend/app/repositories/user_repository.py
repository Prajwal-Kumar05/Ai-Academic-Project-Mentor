import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import User


def get_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email.lower()))


def get_by_id(db: Session, user_id: uuid.UUID) -> User | None:
    return db.get(User, user_id)


def create_user(
    db: Session,
    name: str,
    email: str,
    password_hash: str,
    role: str = "student",
    department: str | None = None,
) -> User:
    user = User(
        name=name,
        email=email.lower(),
        password_hash=password_hash,
        role=role,
        department=department,
    )
    db.add(user)
    db.flush()
    db.refresh(user)
    return user


def list_faculty(db: Session) -> list[User]:
    stmt = select(User).where(User.role == "faculty").order_by(User.name.asc())
    return list(db.scalars(stmt).all())
