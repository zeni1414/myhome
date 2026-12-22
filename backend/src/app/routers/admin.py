from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request

from app.db import get_one
from app.routers.comments import refresh_comment_count
from app.routers.posts import Db, Storage, remove_post
from app.schemas import AdminAction, PasswordIn
from app.services.security import admin_login, require_admin

router = APIRouter(prefix="/api/admin", tags=["admin"])
protected = [Depends(require_admin)]


@router.post("/login")
async def login(request: Request, db: Db, body: PasswordIn):
    return {"token": await admin_login(db, request, body.password)}


async def targets_by_id(db, table: str, ids: set[int]) -> dict[int, dict]:
    if not ids:
        return {}
    return {row["id"]: row for row in await db.select(table, [("id", "in", sorted(ids))])}


@router.get("/reports", dependencies=protected)
async def list_reports(db: Db):
    """처리하지 않은 신고를 대상별로 묶어 보여 준다."""
    reports = await db.select("reports", [("resolved", "eq", False)], order="id.desc")
    targets = {
        kind: await targets_by_id(db, f"{kind}s", {r["target_id"] for r in reports if r["target_type"] == kind})
        for kind in ("post", "comment")
    }
    grouped: dict[tuple[str, int], dict] = {}
    for report in reports:
        kind = report["target_type"]
        key = (kind, report["target_id"])
        entry = grouped.get(key)
        if not entry:
            target = targets[kind].get(report["target_id"])
            if not target or target["status"] == "deleted":
                continue
            is_post = kind == "post"
            entry = grouped[key] = {
                "target_type": kind,
                "target_id": report["target_id"],
                "post_id": target["id"] if is_post else target["post_id"],
                "status": target["status"],
                "nickname": target["nickname"],
                "text": f"{target['title']}\n{target['content']}" if is_post else target["content"],
                "count": 0,
                "reports": [],
            }
        entry["count"] += 1
        entry["reports"].append({"reason": report["reason"], "detail": report["detail"]})
    return {"items": list(grouped.values()), "total": len(grouped)}


@router.patch("/{kind}/{target_id}", dependencies=protected)
async def moderate(db: Db, storage: Storage, kind: Literal["posts", "comments"], target_id: int, body: AdminAction):
    target = await get_one(db, kind, target_id)
    if not target or target["status"] == "deleted":
        raise HTTPException(404, "대상을 찾을 수 없습니다.")
    # 숨김은 계속 목록에 남겨 복구할 수 있게 하고, 복구·삭제하면 신고를 처리 완료로 둔다.
    if body.action != "hide":
        await db.update(
            "reports",
            [("target_type", "eq", kind.removesuffix("s")), ("target_id", "eq", target_id)],
            {"resolved": True},
        )
    if body.action == "delete" and kind == "posts":
        await remove_post(db, storage, target)
        return {"ok": True}
    values: dict = {"status": {"hide": "hidden", "restore": "visible", "delete": "deleted"}[body.action]}
    if body.action == "restore":
        values["report_count"] = 0
    await db.update(kind, [("id", "eq", target_id)], values)
    if kind == "comments":
        await refresh_comment_count(db, target["post_id"])
    return {"ok": True}
