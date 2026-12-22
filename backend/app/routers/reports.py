from fastapi import APIRouter, HTTPException, Request
from sqlalchemy import select

from app.models import Report
from app.routers.comments import get_visible_comment, refresh_comment_count
from app.routers.posts import Db, get_visible_post
from app.schemas import ReportIn
from app.services.security import hash_ip, limiter

router = APIRouter(prefix="/api/reports", tags=["reports"])

HIDE_AFTER = 5


@router.post("", status_code=201)
def create_report(request: Request, db: Db, body: ReportIn):
    get = get_visible_post if body.target_type == "post" else get_visible_comment
    target = get(db, body.target_id)
    reporter = hash_ip(request)
    limiter.throttle(f"report:{reporter}", 60, 10)
    already = db.scalar(
        select(Report.id).where(
            Report.target_type == body.target_type,
            Report.target_id == body.target_id,
            Report.reporter_hash == reporter,
        )
    )
    if already:
        raise HTTPException(409, "이미 신고했습니다.")
    db.add(Report(**body.model_dump(), reporter_hash=reporter))
    target.report_count += 1
    if target.report_count >= HIDE_AFTER:
        target.status = "hidden"
        if body.target_type == "comment":
            refresh_comment_count(db, target.post_id)
    db.commit()
    limiter.add(f"report:{reporter}")
    return {"ok": True}
