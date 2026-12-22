from fastapi import APIRouter, HTTPException, Request

from app.db import get_one, now_iso
from app.routers.posts import Db, get_visible_post
from app.schemas import CommentEdit, CommentIn, CommentOut, PasswordIn
from app.services.security import check_password, hash_ip, hash_password, record, throttle

router = APIRouter(prefix="/api", tags=["comments"])


async def refresh_comment_count(db, post_id: int) -> None:
    count = await db.count("comments", [("post_id", "eq", post_id), ("status", "eq", "visible")])
    await db.update("posts", [("id", "eq", post_id)], {"comment_count": count})


async def get_visible_comment(db, comment_id: int) -> dict:
    comment = await get_one(db, "comments", comment_id)
    if not comment or comment["status"] != "visible":
        raise HTTPException(404, "댓글을 찾을 수 없습니다.")
    await get_visible_post(db, comment["post_id"])
    return comment


def clean_content(content: str) -> str:
    content = content.replace("\r\n", "\n").strip()
    if not content:
        raise HTTPException(422, "댓글 내용을 입력해 주세요.")
    return content


@router.post("/posts/{post_id}/comments", response_model=CommentOut, status_code=201)
async def create_comment(request: Request, db: Db, post_id: int, body: CommentIn):
    await get_visible_post(db, post_id)
    if body.website:
        raise HTTPException(422, "요청 값이 올바르지 않습니다.")
    ip = hash_ip(request)
    await throttle(db, f"comment:{ip}", 10, message="댓글은 10초에 한 번 쓸 수 있습니다.")
    comment = await db.insert(
        "comments",
        {
            "post_id": post_id,
            "nickname": body.nickname.strip() or "익명",
            "content": clean_content(body.content),
            "password_hash": hash_password(body.password),
            "ip_hash": ip,
            "created_at": now_iso(),
        },
    )
    await refresh_comment_count(db, post_id)
    await record(db, f"comment:{ip}")
    return comment


@router.patch("/comments/{comment_id}", response_model=CommentOut)
async def edit_comment(request: Request, db: Db, comment_id: int, body: CommentEdit):
    comment = await get_visible_comment(db, comment_id)
    await check_password(db, request, f"comment:{comment_id}", body.password, comment["password_hash"])
    rows = await db.update("comments", [("id", "eq", comment_id)], {"content": clean_content(body.content)})
    return rows[0]


@router.post("/comments/{comment_id}/delete")
async def delete_comment(request: Request, db: Db, comment_id: int, body: PasswordIn):
    comment = await get_visible_comment(db, comment_id)
    await check_password(db, request, f"comment:{comment_id}", body.password, comment["password_hash"])
    await db.update("comments", [("id", "eq", comment_id)], {"status": "deleted"})
    await refresh_comment_count(db, comment["post_id"])
    return {"ok": True}
