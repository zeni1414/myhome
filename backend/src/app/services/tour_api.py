"""한국관광공사 TourAPI(KorService2) 호출. 인증키는 여기서만 붙인다."""

import logging
import re
import time
from urllib.parse import unquote

import httpx

from app.config import get_settings

BASE_URL = "https://apis.data.go.kr/B551011/KorService2"
LIST_TTL = 60 * 60
DETAIL_TTL = 24 * 60 * 60
CACHE_LIMIT = 500

# httpx의 INFO 로그에는 인증키가 든 주소가 찍힌다.
logging.getLogger("httpx").setLevel(logging.WARNING)


class TourApiError(Exception):
    def __init__(self, message: str, status_code: int = 502):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class TourApi:
    def __init__(self, key: str, transport: httpx.AsyncBaseTransport | None = None):
        # Encoding 키를 넣었어도 두 번 인코딩되지 않게 한 번 푼다.
        self._key = unquote(key.strip())
        self._transport = transport
        self._cache: dict[tuple, tuple[float, tuple[list[dict], int]]] = {}

    async def fetch(self, operation: str, params: dict, ttl: int = LIST_TTL) -> tuple[list[dict], int]:
        """(항목 목록, 전체 건수)를 돌려준다. 성공한 응답만 ttl초 동안 보관한다."""
        if not self._key:
            raise TourApiError("서버에 TOUR_API_KEY가 설정되어 있지 않습니다.", 500)

        cache_key = (operation, *sorted((k, str(v)) for k, v in params.items()))
        cached = self._cache.get(cache_key)
        if cached and cached[0] > time.monotonic():
            return cached[1]

        result = await self._request(operation, params)

        if len(self._cache) >= CACHE_LIMIT:
            self._cache.pop(next(iter(self._cache)))
        self._cache[cache_key] = (time.monotonic() + ttl, result)
        return result

    async def _request(self, operation: str, params: dict) -> tuple[list[dict], int]:
        query = {"serviceKey": self._key, "MobileOS": "ETC", "MobileApp": "myhome", "_type": "json", **params}
        try:
            async with httpx.AsyncClient(transport=self._transport, timeout=10) as client:
                response = await client.get(f"{BASE_URL}/{operation}", params=query)
        except httpx.HTTPError:
            # 예외 내용에는 주소(인증키 포함)가 있으므로 그대로 전달하지 않는다.
            raise TourApiError("TourAPI에 연결하지 못했습니다.") from None

        try:
            data = response.json()
        except ValueError:
            # 인증 오류 등은 _type=json이어도 XML로 올 수 있다.
            found = re.search(r"<(?:returnAuthMsg|errMsg)>([^<]*)<", response.text)
            message = found[1] if found else f"TourAPI 응답을 읽지 못했습니다. (HTTP {response.status_code})"
            raise TourApiError(message) from None

        header = (data.get("response") or {}).get("header") or {}
        if header.get("resultCode") != "0000":
            service = (data.get("OpenAPI_ServiceResponse") or {}).get("cmmMsgHeader") or {}
            raise TourApiError(
                header.get("resultMsg") or data.get("resultMsg") or service.get("errMsg") or "TourAPI 요청이 실패했습니다."
            )

        body = data["response"].get("body") or {}
        # 결과가 없으면 items가 빈 문자열로 온다.
        items = (body.get("items") or {}).get("item") or []
        if isinstance(items, dict):
            items = [items]
        return items, int(body.get("totalCount") or 0)


_client: TourApi | None = None


async def get_tour_api() -> TourApi:
    global _client
    if _client is None:
        _client = TourApi(get_settings().tour_api_key)
    return _client
