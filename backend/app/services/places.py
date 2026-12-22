"""TourAPI 응답을 화면에서 쓰는 모양으로 바꾼다. 값이 비어 있어도 안전하게 처리한다."""

import html
import re

from app.schemas import Place

TYPE_NAMES = {
    "12": "관광지", "14": "문화시설", "15": "축제공연행사", "25": "여행코스",
    "28": "레포츠", "32": "숙박", "38": "쇼핑", "39": "음식점",
}


def clean(value: object) -> str:
    return value.strip() if isinstance(value, str) else ""


def clean_text(value: object) -> str:
    """설명에 섞인 HTML을 일반 글로 바꾼다. 줄바꿈 태그는 줄바꿈으로 남긴다."""
    text = re.sub(r"<br\s*/?>", "\n", clean(value), flags=re.IGNORECASE)
    text = re.sub(r"<[^>]*>", "", text)
    text = html.unescape(text).replace("\xa0", " ")
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def secure_url(value: object) -> str:
    return re.sub(r"^http://", "https://", clean(value), flags=re.IGNORECASE)


def short_region(name: object) -> str:
    """'서울특별시' → '서울', '충청북도' → '충북'"""
    value = clean(name)
    pair = re.fullmatch(r"(충청|전라|경상)(북|남)도", value)
    if pair:
        return pair[1][0] + pair[2]
    return re.sub(r"(통합)?(특별자치시|특별자치도|특별시|광역시|도)$", "", value)


def to_place(item: dict) -> Place:
    address = clean(item.get("addr1"))
    words = address.split()
    return Place(
        id=clean(item.get("contentid")),
        name=clean(item.get("title")) or "이름 없는 여행지",
        region=(short_region(words[0]) if words else "") or "지역 정보 없음",
        category=TYPE_NAMES.get(clean(item.get("contenttypeid")), ""),
        address=address,
        tel=clean(item.get("tel")),
        image=secure_url(item.get("firstimage")),
        description=clean_text(item.get("overview")),
    )
