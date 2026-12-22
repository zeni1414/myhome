from fastapi import APIRouter, HTTPException, Request
from sqlalchemy import func, select, update

from app.db import Session
from app.models import Comment, Post
from app.routers.posts import Db, get_visible_post
from app.schemas import CommentEdit, CommentIn, CommentOut, PasswordIn
from app.services.security import check_password, hash_ip, hash_password, limiter

router = APIRouter(prefix="/api", tags=["comments"])


def refresh_comment_count(db: Session, post_id: int) -> None:
    db.flush()
    count = db.scalar(
        select(func.count()).select_from(Comment).where(Comment.post_id == post_id, Comment.status == "visible")
    )
    db.execute(update(Post).where(Post.id == post_id).values(comment_count=count))


def get_visible_comment(db: Session, comment_id: int) -> Comment:
    comment = db.get(Comment, comment_id)
    if not comment or comment.status != "visible":
        raise HTTPException(404, "댓글을 찾을 수 없습니다.")
    get_visible_post(db, comment.post_id)
    return comment


def clean_content(content: str) -> str:
    content = content.replace("\r\n", "\n").strip()
    if not content:
        raise HTTPException(422, "댓글 내용을 입력해 주세요.")
    return content


@router.post("/posts/{post_id}/comments", response_model=CommentOut, status_code=201)
def create_comment(request: Request, db: Db, post_id: int, body: CommentIn):
    get_visible_post(db, post_id)
    if body.website:
        raise HTTPException(422, "요청 값이 올바르지 않습니다.")
    ip = hash_ip(request)
    limiter.throttle(f"comment:{ip}", 10, message="댓글은 10초에 한 번 쓸 수 있습니다.")
    comment = Comment(
        post_id=post_id,
        nickname=body.nickname.strip() or "익명",
        content=clean_content(body.content),
        password_hash=hash_password(body.password),
        ip_hash=ip,
    )
    db.add(comment)
    refresh_comment_count(db, post_id)
    db.commit()
    limiter.add(f"comment:{ip}")
    return comment


@router.patch("/comments/{comment_id}", response_model=CommentOut)
def edit_comment(request: Request, db: Db, comment_id: int, body: CommentEdit):
    comment = get_visible_comment(db, comment_id)
    check_password(request, f"comment:{comment_id}", body.password, comment.password_hash)
    comment.content = clean_content(body.content)
    db.commit()
    return comment


@router.post("/comments/{comment_id}/delete")
def delete_comment(request: Request, db: Db, comment_id: int, body: PasswordIn):
    comment = get_visible_comment(db, comment_id)
    check_password(request, f"comment:{comment_id}", body.password, comment.password_hash)
    comment.status = "deleted"
    refresh_comment_count(db, comment.post_id)
    db.commit()
    return {"ok": True}
