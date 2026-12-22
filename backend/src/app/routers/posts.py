from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile

from app.db import DbError, get_db, get_one, now_iso
from app.schemas import Category, LikeIn, PasswordIn, PostDetail, PostList, PostSummary
from app.services.places import to_place
from app.services.security import check_password, hash_ip, hash_password, record, throttle
from app.services.storage import MAX_IMAGES, get_storage, process_image
from app.services.tour_api import DETAIL_TTL, TourApi, get_tour_api

router = APIRouter(prefix="/api/posts", tags=["posts"])

Db = Annotated[object, Depends(get_db)]
Tour = Annotated[TourApi, Depends(get_tour_api)]
Storage = Annotated[object, Depends(get_storage)]


async def get_visible_post(db, post_id: int) -> dict:
    post = await get_one(db, "posts", post_id)
    if not post or post["status"] != "visible":
        raise HTTPException(404, "글을 찾을 수 없습니다.")
    return post


async def post_images(db, post_id: int) -> list[dict]:
    return await db.select("post_images", [("post_id", "eq", post_id)], order="position.asc")


def summary(post: dict, has_image: bool) -> dict:
    fields = PostSummary.model_fields.keys() - {"has_image"}
    return {**{name: post[name] for name in fields}, "has_image": has_image}


async def detail(db, storage, post: dict, liked: bool = False) -> PostDetail:
    images = await post_images(db, post["id"])
    comments = await db.select("comments", [("post_id", "eq", post["id"]), ("status", "eq", "visible")], order="id.asc")
    return PostDetail(
        **summary(post, bool(images)),
        content=post["content"],
        updated_at=post["updated_at"],
        liked=liked,
        images=[{"id": i["id"], "url": storage.url(i["path"])} for i in images],
        comments=[{key: c[key] for key in ("id", "nickname", "content", "created_at")} for c in comments],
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


async def prepare_images(files: list[UploadFile], kept: int) -> list[bytes]:
    files = [f for f in files if f.filename]
    if kept + len(files) > MAX_IMAGES:
        raise HTTPException(422, f"사진은 {MAX_IMAGES}장까지 올릴 수 있습니다.")
    return [await process_image(f) for f in files]


@router.get("", response_model=PostList)
async def list_posts(
    db: Db,
    category: Category | None = None,
    keyword: Annotated[str, Query(max_length=50)] = "",
    place_id: Annotated[str, Query(max_length=20)] = "",
    page: Annotated[int, Query(ge=1, le=10000)] = 1,
    size: Annotated[int, Query(ge=1, le=50)] = 20,
):
    where = [("status", "eq", "visible")]
    if category:
        where.append(("category", "eq", category))
    if keyword.strip():
        where.append(("title", "contains", keyword.strip()))
    if place_id:
        where.append(("place_id", "eq", place_id))
    total = await db.count("posts", where)
    posts = await db.select("posts", where, order="id.desc", offset=(page - 1) * size, limit=size)
    with_image = set()
    if posts:
        images = await db.select("post_images", [("post_id", "in", [p["id"] for p in posts])])
        with_image = {i["post_id"] for i in images}
    return {"items": [summary(p, p["id"] in with_image) for p in posts], "total": total}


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
    await throttle(db, f"post:{ip}", 60, message="글은 1분에 한 번 쓸 수 있습니다.")
    fields = clean_fields(nickname, title, content)
    password_hash = hash_password(password)
    fields |= await place_fields(tour, place_id)
    processed = await prepare_images(images, 0)

    paths: list[str] = []
    post = None
    try:
        for data in processed:
            paths.append(await storage.save(data))
        post = await db.insert(
            "posts",
            fields
            | {
                "category": category,
                "password_hash": password_hash,
                "ip_hash": ip,
                "created_at": now_iso(),
                "updated_at": now_iso(),
            },
        )
        for position, path in enumerate(paths, 1):
            await db.insert("post_images", {"post_id": post["id"], "path": path, "position": position})
    except Exception:
        # 저장 도중 실패하면 반쯤 만들어진 글과 사진을 지운다.
        if post:
            await db.delete("posts", [("id", "eq", post["id"])])
        await storage.delete(paths)
        raise
    await record(db, f"post:{ip}")
    return await detail(db, storage, post)


@router.get("/{post_id}", response_model=PostDetail)
async def get_post(request: Request, db: Db, storage: Storage, post_id: int, client_id: str = ""):
    post = await get_visible_post(db, post_id)
    liked = bool(client_id) and bool(
        await db.select("post_likes", [("post_id", "eq", post_id), ("voter_hash", "eq", hash_ip(request, client_id))])
    )
    return await detail(db, storage, post, liked)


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
    post = await get_visible_post(db, post_id)
    await check_password(db, request, f"post:{post_id}", password, post["password_hash"])
    fields = clean_fields(nickname, title, content)
    if place_id != (post["place_id"] or ""):
        fields |= await place_fields(tour, place_id)

    current = await post_images(db, post_id)
    kept = [i for i in current if i["id"] in keep_image_ids]
    removed = [i for i in current if i["id"] not in keep_image_ids]
    processed = await prepare_images(images, len(kept))
    added: list[str] = []
    try:
        for data in processed:
            added.append(await storage.save(data))
        for position, path in enumerate(added, len(kept) + 1):
            await db.insert("post_images", {"post_id": post_id, "path": path, "position": position})
        values = fields | {"category": category, "updated_at": now_iso()}
        post = (await db.update("posts", [("id", "eq", post_id)], values))[0]
    except Exception:
        if added:
            for path in added:
                await db.delete("post_images", [("post_id", "eq", post_id), ("path", "eq", path)])
            await storage.delete(added)
        raise
    for image in removed:
        await db.delete("post_images", [("id", "eq", image["id"])])
    for position, image in enumerate(kept, 1):
        if image["position"] != position:
            await db.update("post_images", [("id", "eq", image["id"])], {"position": position})
    await storage.delete([i["path"] for i in removed])
    return await detail(db, storage, post)


async def remove_post(db, storage, post: dict) -> None:
    """글은 상태만 바꾸고, 사진 파일은 바로 지운다."""
    await db.update("posts", [("id", "eq", post["id"])], {"status": "deleted"})
    images = await db.delete("post_images", [("post_id", "eq", post["id"])])
    await storage.delete([i["path"] for i in images])


@router.post("/{post_id}/delete")
async def delete_post(request: Request, db: Db, storage: Storage, post_id: int, body: PasswordIn):
    post = await get_visible_post(db, post_id)
    await check_password(db, request, f"post:{post_id}", body.password, post["password_hash"])
    await remove_post(db, storage, post)
    return {"ok": True}


@router.post("/{post_id}/like")
async def toggle_like(request: Request, db: Db, post_id: int, body: LikeIn):
    await get_visible_post(db, post_id)
    voter = hash_ip(request, body.client_id)
    ip = hash_ip(request)
    await throttle(db, f"like:{ip}", 60, 30)
    await record(db, f"like:{ip}")
    removed = await db.delete("post_likes", [("post_id", "eq", post_id), ("voter_hash", "eq", voter)])
    if not removed:
        try:
            await db.insert("post_likes", {"post_id": post_id, "voter_hash": voter})
        except DbError as error:
            if error.status_code != 409:
                raise
            raise HTTPException(409, "잠시 후 다시 시도해 주세요.") from None
    count = await db.count("post_likes", [("post_id", "eq", post_id)])
    await db.update("posts", [("id", "eq", post_id)], {"like_count": count})
    return {"liked": not removed, "like_count": count}
