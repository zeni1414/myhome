from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile
from sqlalchemy import delete, func, select, update
from sqlalchemy.exc import IntegrityError

from app.db import Session, get_db
from app.models import Comment, Post, PostImage, PostLike, now
from app.schemas import Category, LikeIn, PasswordIn, PostDetail, PostList, PostSummary
from app.services.places import to_place
from app.services.security import check_password, hash_ip, hash_password, limiter
from app.services.storage import MAX_IMAGES, get_storage, process_image
from app.services.tour_api import DETAIL_TTL, TourApi, get_tour_api

router = APIRouter(prefix="/api/posts", tags=["posts"])

Db = Annotated[Session, Depends(get_db)]
Tour = Annotated[TourApi, Depends(get_tour_api)]
Storage = Annotated[object, Depends(get_storage)]


def get_visible_post(db: Session, post_id: int) -> Post:
    post = db.get(Post, post_id)
    if not post or post.status != "visible":
        raise HTTPException(404, "글을 찾을 수 없습니다.")
    return post


def summary(post: Post) -> dict:
    fields = PostSummary.model_fields.keys() - {"has_image"}
    return {**{name: getattr(post, name) for name in fields}, "has_image": bool(post.images)}


def detail(db: Session, storage, post: Post, liked: bool = False) -> PostDetail:
    comments = db.scalars(
        select(Comment).where(Comment.post_id == post.id, Comment.status == "visible").order_by(Comment.id)
    )
    return PostDetail(
        **summary(post),
        content=post.content,
        updated_at=post.updated_at,
        liked=liked,
        images=[{"id": i.id, "url": storage.url(i.path)} for i in post.images],
        comments=[{"id": c.id, "nickname": c.nickname, "content": c.content, "created_at": c.created_at} for c in comments],
    )


def clean_fields(nickname: str, title: str, content: str) -> dict:
    nickname, title, content = nickname.strip() or "익명", title.strip(), content.replace("\r\n", "\n").strip()
    if len(nickname) > 20:
        raise HTTPException(422, "닉네임은 20자까지입니다.")
    if not 1 <= len(title) <= 100:
        raise HTTPException(422, "제목은 1자 이상 100자 이하로 입력해 주세요.")
    if not 1 <= len(content) <= 5000:
        raise HTTPException(422, "내용은 1자 이상 5,000자 이하로 입력해 주세요.")
    return {"nickname": nickname, "title": title, "content": content}


async def place_fields(tour: TourApi, place_id: str) -> dict:
    """여행지 이름은 브라우저 값을 믿지 않고 서버가 조회한다."""
    if not place_id:
        return {"place_id": None, "place_name": None}
    if not (place_id.isdigit() and len(place_id) <= 20):
        raise HTTPException(422, "여행지 정보가 올바르지 않습니다.")
    items, _ = await tour.fetch("detailCommon2", {"contentId": place_id}, ttl=DETAIL_TTL)
    if not items:
        raise HTTPException(422, "연결할 여행지를 찾을 수 없습니다.")
    return {"place_id": place_id, "place_name": to_place(items[0]).name}


def prepare_images(files: list[UploadFile], kept: int) -> list[bytes]:
    files = [f for f in files if f.filename]
    if kept + len(files) > MAX_IMAGES:
        raise HTTPException(422, f"사진은 {MAX_IMAGES}장까지 올릴 수 있습니다.")
    return [process_image(f) for f in files]


@router.get("", response_model=PostList)
def list_posts(
    db: Db,
    category: Category | None = None,
    keyword: Annotated[str, Query(max_length=50)] = "",
    place_id: Annotated[str, Query(max_length=20)] = "",
    page: Annotated[int, Query(ge=1, le=10000)] = 1,
    size: Annotated[int, Query(ge=1, le=50)] = 20,
):
    where = [Post.status == "visible"]
    if category:
        where.append(Post.category == category)
    if keyword.strip():
        where.append(Post.title.icontains(keyword.strip(), autoescape=True))
    if place_id:
        where.append(Post.place_id == place_id)
    total = db.scalar(select(func.count()).select_from(Post).where(*where))
    posts = db.scalars(select(Post).where(*where).order_by(Post.id.desc()).offset((page - 1) * size).limit(size))
    return {"items": [summary(p) for p in posts], "total": total}


@router.post("", response_model=PostDetail, status_code=201)
async def create_post(
    request: Request,
    db: Db,
    tour: Tour,
    storage: Storage,
    category: Annotated[Category, Form()],
    password: Annotated[str, Form()],
    title: Annotated[str, Form()],
    content: Annotated[str, Form()],
    nickname: Annotated[str, Form()] = "",
    place_id: Annotated[str, Form()] = "",
    website: Annotated[str, Form()] = "",
    images: Annotated[list[UploadFile], File()] = [],
):
    if website:
        raise HTTPException(422, "요청 값이 올바르지 않습니다.")
    ip = hash_ip(request)
    limiter.throttle(f"post:{ip}", 60, message="글은 1분에 한 번 쓸 수 있습니다.")
    fields = clean_fields(nickname, title, content)
    password_hash = hash_password(password)
    fields |= await place_fields(tour, place_id)
    processed = prepare_images(images, 0)

    post = Post(category=category, password_hash=password_hash, ip_hash=ip, **fields)
    paths: list[str] = []
    try:
        for position, data in enumerate(processed, 1):
            paths.append(storage.save(data))
            post.images.append(PostImage(path=paths[-1], position=position))
        db.add(post)
        db.commit()
    except Exception:
        storage.delete(paths)
        raise
    limiter.add(f"post:{ip}")
    return detail(db, storage, post)


@router.get("/{post_id}", response_model=PostDetail)
def get_post(request: Request, db: Db, storage: Storage, post_id: int, client_id: str = ""):
    post = get_visible_post(db, post_id)
    liked = bool(client_id) and db.get(PostLike, (post_id, hash_ip(request, client_id))) is not None
    return detail(db, storage, post, liked)


@router.patch("/{post_id}", response_model=PostDetail)
async def edit_post(
    request: Request,
    db: Db,
    tour: Tour,
    storage: Storage,
    post_id: int,
    category: Annotated[Category, Form()],
    password: Annotated[str, Form()],
    title: Annotated[str, Form()],
    content: Annotated[str, Form()],
    nickname: Annotated[str, Form()] = "",
    place_id: Annotated[str, Form()] = "",
    keep_image_ids: Annotated[list[int], Form()] = [],
    images: Annotated[list[UploadFile], File()] = [],
):
    post = get_visible_post(db, post_id)
    check_password(request, f"post:{post_id}", password, post.password_hash)
    fields = clean_fields(nickname, title, content)
    if place_id != (post.place_id or ""):
        fields |= await place_fields(tour, place_id)

    kept = [i for i in post.images if i.id in keep_image_ids]
    removed = [i.path for i in post.images if i.id not in keep_image_ids]
    processed = prepare_images(images, len(kept))
    added: list[str] = []
    try:
        for data in processed:
            added.append(storage.save(data))
        post.images = kept + [PostImage(path=path, position=0) for path in added]
        for position, image in enumerate(post.images, 1):
            image.position = position
        for name, value in (fields | {"category": category, "updated_at": now()}).items():
            setattr(post, name, value)
        db.commit()
    except Exception:
        storage.delete(added)
        raise
    storage.delete(removed)
    return detail(db, storage, post)


def remove_post(db: Session, storage, post: Post) -> None:
    """글은 상태만 바꾸고, 사진 파일은 바로 지운다."""
    paths = [i.path for i in post.images]
    post.status = "deleted"
    post.images = []
    db.commit()
    storage.delete(paths)


@router.post("/{post_id}/delete")
def delete_post(request: Request, db: Db, storage: Storage, post_id: int, body: PasswordIn):
    post = get_visible_post(db, post_id)
    check_password(request, f"post:{post_id}", body.password, post.password_hash)
    remove_post(db, storage, post)
    return {"ok": True}


@router.post("/{post_id}/like")
def toggle_like(request: Request, db: Db, post_id: int, body: LikeIn):
    get_visible_post(db, post_id)
    voter = hash_ip(request, body.client_id)
    ip = hash_ip(request)
    limiter.throttle(f"like:{ip}", 60, 30)
    limiter.add(f"like:{ip}")
    removed = db.execute(delete(PostLike).where(PostLike.post_id == post_id, PostLike.voter_hash == voter)).rowcount
    if not removed:
        db.add(PostLike(post_id=post_id, voter_hash=voter))
    try:
        db.flush()
    except IntegrityError:
        raise HTTPException(409, "잠시 후 다시 시도해 주세요.") from None
    count = db.scalar(select(func.count()).select_from(PostLike).where(PostLike.post_id == post_id))
    db.execute(update(Post).where(Post.id == post_id).values(like_count=count))
    db.commit()
    return {"liked": not removed, "like_count": count}
