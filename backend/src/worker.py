"""Cloudflare Workers 시작점. 웹 요청은 FastAPI로, 하루 한 번의 정리 작업은 scheduled로 처리한다."""

from workers import WorkerEntrypoint, asgi

from app.db import cleanup, get_db
from app.main import app


class Default(WorkerEntrypoint):
    async def fetch(self, request):
        return await asgi.fetch(app, request, self.env, self.ctx)

    async def scheduled(self, controller, env=None, ctx=None):
        await cleanup(await get_db())
