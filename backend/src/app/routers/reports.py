from fastapi import APIRouter, HTTPException, Request

from app.db import DbError
from app.routers.comments import get_visible_comment, refresh_comment_count
from app.routers.posts import Db, get_visible_post
from app.schemas import ReportIn
from app.services.security import hash_ip, record, throttle

router = APIRouter(prefix="/api/reports", tags=["reports"])

HIDE_AFTER = 5


@router.post("", status_code=201)
async def create_report(request: Request, db: Db, body: ReportIn):
    get = get_visible_post if body.target_type == "post" else get_visible_comment
    target = await get(db, body.target_id)
    reporter = hash_ip(request)
    await throttle(db, f"report:{reporter}", 60, 10)
    try:
        # 같은 사람이 같은 대상을 두 번 신고하면 DB의 중복 금지 규칙에 걸린다.
        await db.insert("reports", body.model_dump() | {"reporter_hash": reporter})
    except DbError as error:
        if error.status_code != 409:
            raise
        raise HTTPException(409, "이미 신고했습니다.") from None
    count = await db.count(
        "reports",
        [("target_type", "eq", body.target_type), ("target_id", "eq", body.target_id), ("resolved", "eq", False)],
    )
    values: dict = {"report_count": count}
    if count >= HIDE_AFTER:
        values["status"] = "hidden"
    table = "posts" if body.target_type == "post" else "comments"
    await db.update(table, [("id", "eq", body.target_id)], values)
    if body.target_type == "comment" and "status" in values:
        await refresh_comment_count(db, target["post_id"])
    await record(db, f"report:{reporter}")
    return {"ok": True}
