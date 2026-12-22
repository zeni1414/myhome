from datetime import UTC, datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, Field

# SQLite는 시간대를 저장하지 않으므로 UTC로 표시해 내려준다.
UtcTime = Annotated[datetime, AfterValidator(lambda v: v if v.tzinfo else v.replace(tzinfo=UTC))]
Category = Literal["review", "question", "recommend", "free"]


class Place(BaseModel):
    """화면(PlaceCard, PlaceDetail)이 쓰는 여행지 모양."""

    id: str
    name: str
    region: str
    category: str = ""
    address: str = ""
    tel: str = ""
    image: str = ""
    description: str = ""


class PlaceList(BaseModel):
    items: list[Place]
    total: int


class PostSummary(BaseModel):
    id: int
    category: Category
    nickname: str
    title: str
    place_id: str | None
    place_name: str | None
    like_count: int
    comment_count: int
    has_image: bool
    created_at: UtcTime


class PostList(BaseModel):
    items: list[PostSummary]
    total: int


class ImageOut(BaseModel):
    id: int
    url: str


class CommentOut(BaseModel):
    id: int
    nickname: str
    content: str
    created_at: UtcTime


class PostDetail(PostSummary):
    content: str
    updated_at: UtcTime
    liked: bool = False
    images: list[ImageOut] = []
    comments: list[CommentOut] = []


class PasswordIn(BaseModel):
    password: str = Field(max_length=100)


class CommentIn(BaseModel):
    nickname: str = Field("", max_length=20)
    password: str = Field(max_length=100)
    content: str = Field(max_length=1000)
    website: str = ""  # 사람에게는 보이지 않는 함정 칸


class CommentEdit(PasswordIn):
    content: str = Field(max_length=1000)


class LikeIn(BaseModel):
    client_id: str = Field(min_length=8, max_length=64)


class ReportIn(BaseModel):
    target_type: Literal["post", "comment"]
    target_id: int
    reason: Literal["ad", "abuse", "privacy", "etc"]
    detail: str = Field("", max_length=200)


class AdminAction(BaseModel):
    action: Literal["hide", "restore", "delete"]
