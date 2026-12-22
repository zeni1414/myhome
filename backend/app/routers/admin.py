from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select, update

from app.models import Comment, Post, Report
from app.routers.comments import refresh_comment_count
from app.routers.posts import Db, Storage, remove_post
from app.schemas import AdminAction, PasswordIn
from app.services.security import admin_login, require_admin

router = APIRouter(prefix="/api/admin", tags=["admin"])
protected = [Depends(require_admin)]
MODELS = {"posts": Post, "comments": Comment}


@router.post("/login")
def login(request: Request, body: PasswordIn):
    return {"token": admin_login(request, body.password)}


@router.get("/reports", dependencies=protected)
def list_reports(db: Db):
    """처리하지 않은 신고를 대상별로 묶어 보여 준다."""
    grouped: dict[tuple[str, int], dict] = {}
    for report in db.scalars(select(Report).where(Report.resolved.is_(False)).order_by(Report.id.desc())):
        key = (report.target_type, report.target_id)
        entry = grouped.get(key)
        if not entry:
            model = Post if report.target_type == "post" else Comment
            target = db.get(model, report.target_id)
            if not target or target.status == "deleted":
                continue
            entry = grouped[key] = {
                "target_type": report.target_type,
                "target_id": report.target_id,
                "post_id": target.id if model is Post else target.post_id,
                "status": target.status,
                "nickname": target.nickname,
                "text": f"{target.title}\n{target.content}" if model is Post else target.content,
                "count": 0,
                "reports": [],
            }
        entry["count"] += 1
        entry["reports"].append({"reason": report.reason, "detail": report.detail})
    return {"items": list(grouped.values()), "total": len(grouped)}


@router.patch("/{kind}/{target_id}", dependencies=protected)
def moderate(db: Db, storage: Storage, kind: Literal["posts", "comments"], target_id: int, body: AdminAction):
    target = db.get(MODELS[kind], target_id)
    if not target or target.status == "deleted":
        raise HTTPException(404, "대상을 찾을 수 없습니다.")
    # 숨김은 계속 목록에 남겨 복구할 수 있게 하고, 복구·삭제하면 신고를 처리 완료로 둔다.
    if body.action != "hide":
        db.execute(
            update(Report)
            .where(Report.target_type == kind.removesuffix("s"), Report.target_id == target_id)
            .values(resolved=True)
        )
    if body.action == "delete" and kind == "posts":
        remove_post(db, storage, target)
        return {"ok": True}
    target.status = {"hide": "hidden", "restore": "visible", "delete": "deleted"}[body.action]
    if body.action == "restore":
        target.report_count = 0
    if kind == "comments":
        refresh_comment_count(db, target.post_id)
    db.commit()
    return {"ok": True}
