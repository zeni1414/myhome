"""Supabase를 웹 주소(PostgREST)로 읽고 쓴다.

Cloudflare Workers에서는 데이터베이스에 직접 접속하는 드라이버를 쓸 수 없어 HTTPS를 사용한다.
조건은 (열, 연산, 값) 목록이고 연산은 eq, neq, gte, lt, in, contains 다.
"""

from datetime import UTC, datetime, timedelta
from functools import lru_cache

import httpx

from app.config import get_settings

IP_HASH_DAYS = 30


class DbError(Exception):
    def __init__(self, message: str = "데이터베이스에 연결하지 못했습니다.", status_code: int = 502):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def now_iso() -> str:
    return datetime.now(UTC).isoformat()


def ago_iso(**delta) -> str:
    return (datetime.now(UTC) - timedelta(**delta)).isoformat()


def to_filter(op: str, value) -> str:
    if op == "in":
        return f"in.({','.join(str(int(v)) for v in value)})"
    if op == "contains":
        # ilike의 특수문자를 글자 그대로 찾게 한다. *는 PostgREST가 %로 바꾸므로 '아무 글자 하나'로 둔다.
        text = str(value).replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_").replace("*", "_")
        return f"ilike.*{text}*"
    if isinstance(value, bool):
        value = "true" if value else "false"
    return f"{op}.{value}"


class RestDb:
    def __init__(self, url: str, key: str, transport: httpx.AsyncBaseTransport | None = None):
        self._base = f"{url.rstrip('/')}/rest/v1"
        self._headers = {"apikey": key, "Authorization": f"Bearer {key}"}
        self._transport = transport

    async def _send(self, method: str, table: str, params: list, *, json=None, prefer: str = "") -> httpx.Response:
        headers = self._headers | ({"Prefer": prefer} if prefer else {})
        try:
            async with httpx.AsyncClient(transport=self._transport, timeout=20) as client:
                response = await client.request(
                    method, f"{self._base}/{table}", params=params, json=json, headers=headers
                )
        except httpx.HTTPError:
            raise DbError() from None
        if response.status_code == 409:
            raise DbError("이미 처리된 요청입니다.", 409)
        # 범위를 벗어난 쪽 번호(416)는 빈 목록으로 다룬다.
        if response.is_error and response.status_code != 416:
            print(f"[db] {method} {table} 실패: {response.status_code}")
            raise DbError()
        return response

    @staticmethod
    def _params(where) -> list:
        return [(column, to_filter(op, value)) for column, op, value in where]

    async def select(self, table: str, where=(), *, order: str = "", offset: int = 0, limit: int | None = None):
        params = [("select", "*"), *self._params(where)]
        if order:
            params.append(("order", order))
        if offset:
            params.append(("offset", str(offset)))
        if limit is not None:
            params.append(("limit", str(limit)))
        response = await self._send("GET", table, params)
        return [] if response.status_code == 416 else response.json()

    async def count(self, table: str, where=()) -> int:
        params = [("select", "*"), *self._params(where), ("limit", "1")]
        response = await self._send("GET", table, params, prefer="count=exact")
        # Content-Range: 0-0/57
        return int(response.headers.get("content-range", "/0").rsplit("/", 1)[-1])

    async def insert(self, table: str, row: dict) -> dict:
        response = await self._send("POST", table, [], json=row, prefer="return=representation")
        return response.json()[0]

    async def update(self, table: str, where, values: dict) -> list[dict]:
        response = await self._send(
            "PATCH", table, self._params(where), json=values, prefer="return=representation"
        )
        return response.json()

    async def delete(self, table: str, where) -> list[dict]:
        response = await self._send("DELETE", table, self._params(where), prefer="return=representation")
        return response.json()


@lru_cache
def _rest_db(url: str, key: str) -> RestDb:
    return RestDb(url, key)


async def get_db() -> RestDb:
    settings = get_settings()
    if not (settings.supabase_url and settings.supabase_service_key):
        raise DbError("서버에 SUPABASE_URL과 SUPABASE_SERVICE_KEY가 설정되어 있지 않습니다.", 500)
    return _rest_db(settings.supabase_url, settings.supabase_service_key)


async def get_one(db, table: str, row_id: int) -> dict | None:
    rows = await db.select(table, [("id", "eq", row_id)], limit=1)
    return rows[0] if rows else None


async def cleanup(db) -> None:
    """30일이 지난 IP 해시와 하루가 지난 횟수 제한 기록을 지운다(하루 한 번 실행)."""
    for table in ("posts", "comments"):
        await db.update(
            table, [("created_at", "lt", ago_iso(days=IP_HASH_DAYS)), ("ip_hash", "neq", "")], {"ip_hash": ""}
        )
    await db.delete("rate_events", [("created_at", "lt", ago_iso(days=1))])
