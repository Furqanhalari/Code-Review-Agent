from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import DATABASE_URL
from app.models import Base

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


def init_db() -> None:
    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def save_review(
    db: Session,
    *,
    source_type: str,
    source_reference: str,
    pr_title: str | None,
    summary: str,
    issues: list[dict],
):
    from app.models import Review, ReviewIssue

    review = Review(
        source_type=source_type,
        source_reference=source_reference,
        pr_title=pr_title,
        summary=summary,
    )
    db.add(review)
    db.flush()

    for item in issues:
        db.add(
            ReviewIssue(
                review_id=review.id,
                file_path=item["file_path"],
                line_number=item.get("line_number"),
                severity=item["severity"],
                category=item["category"],
                issue=item["issue"],
                suggestion=item["suggestion"],
            )
        )

    db.commit()
    db.refresh(review)
    return review
