from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.config import get_settings
from app.db import DbError
from app.routers import admin, comments, places, posts, reports
from app.services.tour_api import TourApiError

class LazyCORS:
    """허용 주소를 첫 요청 때 읽는다.

    Workers는 배포할 때 이 파일을 미리 실행해 두는데 그때는 비밀값과 변수가 없으므로,
    파일을 읽는 시점에는 설정을 읽으면 안 된다.
    """

    def __init__(self, app):
        self.app = app
        self.cors = None

    async def __call__(self, scope, receive, send):
        if self.cors is None:
            self.cors = CORSMiddleware(
                self.app, allow_origins=get_settings().origins, allow_methods=["*"], allow_headers=["*"]
            )
        await self.cors(scope, receive, send)


app = FastAPI(title="myhome API")
app.add_middleware(LazyCORS)
for module in (places, posts, comments, reports, admin):
    app.include_router(module.router)


# 화면이 기대하는 오류 형식은 {"error": "..."} 하나다.
def error_response(status_code: int, message: str) -> JSONResponse:
    return JSONResponse({"error": message}, status_code=status_code)


@app.exception_handler(TourApiError)
async def on_tour_error(_: Request, exc: TourApiError):
    return error_response(exc.status_code, exc.message)


@app.exception_handler(DbError)
async def on_db_error(_: Request, exc: DbError):
    return error_response(exc.status_code, exc.message)


@app.exception_handler(HTTPException)
async def on_http_error(_: Request, exc: HTTPException):
    return error_response(exc.status_code, str(exc.detail))


@app.exception_handler(RequestValidationError)
async def on_validation_error(_: Request, exc: RequestValidationError):
    return error_response(422, "요청 값이 올바르지 않습니다.")


@app.get("/health")
async def health():
    return {"status": "ok"}
