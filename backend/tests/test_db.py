"""Supabase로 보내는 요청의 모양을 확인한다."""

import asyncio

import httpx

from app.db import DbError, RestDb


def test_rest_requests():
    seen = []

    def handler(request):
        seen.append(request)
        if request.method == "POST":
            return httpx.Response(409, json={})
        return httpx.Response(200, json=[], headers={"content-range": "*/7"})

    db = RestDb("http://x.invalid/", "secret", transport=httpx.MockTransport(handler))

    async def run():
        where = [("status", "eq", "visible"), ("title", "contains", "100%_*"), ("id", "in", [1, 2])]
        assert await db.count("posts", where) == 7
        await db.select("posts", where, order="id.desc", offset=20, limit=20)
        try:
            await db.insert("reports", {})
        except DbError as error:
            assert error.status_code == 409

    asyncio.run(run())
    params = dict(seen[1].url.params)
    assert params["status"] == "eq.visible" and params["id"] == "in.(1,2)"
    assert params["title"] == "ilike.*100\\%\\__*"
    assert params["order"] == "id.desc" and params["offset"] == "20" and params["limit"] == "20"
    assert seen[0].headers["prefer"] == "count=exact" and seen[0].headers["apikey"] == "secret"
    assert str(seen[0].url).startswith("http://x.invalid/rest/v1/posts?")
