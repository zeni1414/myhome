from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query

from app.schemas import Place, PlaceList
from app.services.places import short_region, to_place
from app.services.tour_api import DETAIL_TTL, TourApi, TourApiError, get_tour_api

router = APIRouter(prefix="/api/places", tags=["places"])

Tour = Annotated[TourApi, Depends(get_tour_api)]


async def find_region_code(tour: TourApi, keyword: str) -> str | None:
    """검색어가 지역 이름이면 지역 코드를 돌려준다. 코드 조회에 실패하면 이름 검색으로 넘어간다."""
    try:
        regions, _ = await tour.fetch("ldongCode2", {"numOfRows": 100}, ttl=DETAIL_TTL)
    except TourApiError:
        return None
    for region in regions:
        name = region.get("name", "")
        if keyword in (name, short_region(name)):
            return str(region.get("code", "")) or None
    return None


@router.get("", response_model=PlaceList)
async def list_places(
    tour: Tour,
    keyword: Annotated[str, Query(max_length=50)] = "",
    page: Annotated[int, Query(ge=1, le=10000)] = 1,
    size: Annotated[int, Query(ge=1, le=50)] = 12,
):
    keyword = keyword.strip()
    params: dict = {"numOfRows": size, "pageNo": page, "arrange": "C"}
    operation = "areaBasedList2"
    if keyword:
        code = await find_region_code(tour, keyword)
        if code:
            params["lDongRegnCd"] = code
        else:
            operation = "searchKeyword2"
            params["keyword"] = keyword

    items, total = await tour.fetch(operation, params)
    return PlaceList(items=[p for p in map(to_place, items) if p.id], total=total)


@router.get("/{place_id}", response_model=Place)
async def get_place(tour: Tour, place_id: Annotated[str, Path(pattern=r"^\d{1,20}$")]):
    items, _ = await tour.fetch("detailCommon2", {"contentId": place_id}, ttl=DETAIL_TTL)
    if not items:
        raise HTTPException(404, "여행지를 찾을 수 없습니다.")
    return to_place(items[0])
