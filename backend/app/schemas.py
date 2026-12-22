from pydantic import BaseModel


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
