import time
from collections import defaultdict
from pathlib import Path

from fastapi import Depends, FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session, joinedload

from app.db import get_db, init_db, save_review
from app.models import Review
from app.schemas import HealthResponse
from app.services import github, reviewer

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(title="AI PR Review Coach")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")


@app.on_event("startup")
def on_startup():
    init_db()


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse(
        request, "index.html", {"error": None, "pr_url": "", "raw_diff": ""}
    )


@app.post("/reviews", response_class=HTMLResponse)
async def create_review(
    request: Request,
    pr_url: str = Form(""),
    raw_diff: str = Form(""),
    db: Session = Depends(get_db),
):
    pr_url = pr_url.strip()
    raw_diff = raw_diff.strip()

    if not pr_url and not raw_diff:
        return templates.TemplateResponse(
            request,
            "index.html",
            {
                "error": "Provide a GitHub PR URL or paste a raw diff.",
                "pr_url": pr_url,
                "raw_diff": raw_diff,
            },
            status_code=400,
        )

    if pr_url and raw_diff:
        return templates.TemplateResponse(
            request,
            "index.html",
            {
                "error": "Provide either a PR URL or a raw diff, not both.",
                "pr_url": pr_url,
                "raw_diff": raw_diff,
            },
            status_code=400,
        )

    source_type = "pr_url" if pr_url else "raw_diff"
    pr_title = None

    try:
        if pr_url:
            diff_text, pr_title = await github.fetch_pr_diff(pr_url)
            source_reference = pr_url
        else:
            diff_text = raw_diff
            source_reference = "pasted diff"

        result = await reviewer.generate_review(diff_text)
        saved = save_review(
            db,
            source_type=source_type,
            source_reference=source_reference,
            pr_title=pr_title,
            summary=result.summary,
            issues=[issue.model_dump() for issue in result.issues],
        )
        return RedirectResponse(url=f"/reviews/{saved.id}", status_code=303)
    except ValueError as exc:
        return templates.TemplateResponse(
            request,
            "index.html",
            {"error": str(exc), "pr_url": pr_url, "raw_diff": raw_diff},
            status_code=400,
        )
    except Exception as exc:
        return templates.TemplateResponse(
            request,
            "index.html",
            {
                "error": f"Review failed: {exc}",
                "pr_url": pr_url,
                "raw_diff": raw_diff,
            },
            status_code=500,
        )


@app.get("/reviews/{review_id}", response_class=HTMLResponse)
async def show_review(review_id: int, request: Request, db: Session = Depends(get_db)):
    review = (
        db.query(Review)
        .options(joinedload(Review.issues))
        .filter(Review.id == review_id)
        .first()
    )
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")

    issues_by_file: dict[str, list] = defaultdict(list)
    for issue in review.issues:
        issues_by_file[issue.file_path].append(issue)

    return templates.TemplateResponse(
        request,
        "review.html",
        {"review": review, "issues_by_file": dict(issues_by_file)},
    )


@app.get("/history", response_class=HTMLResponse)
async def history(request: Request, db: Session = Depends(get_db)):
    reviews = db.query(Review).order_by(Review.created_at.desc()).all()
    return templates.TemplateResponse(
        request, "history.html", {"reviews": reviews}
    )


@app.get("/api/health", response_model=HealthResponse)
async def health():
    return HealthResponse(status="ok", timestamp=time.time())
