from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException

from app.config import get_settings
from app.db import init_db
from app.routers import admin, comments, places, posts, reports
from app.services.storage import UPLOAD_DIR
from app.services.tour_api import TourApiError

@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="myhome API", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().origins,
    allow_methods=["*"],
    allow_headers=["*"],
)
for module in (places, posts, comments, reports, admin):
    app.include_router(module.router)
# Supabase를 연결하지 않았을 때 첨부 사진을 내려준다.
app.mount("/api/uploads", StaticFiles(directory=UPLOAD_DIR, check_dir=False), name="uploads")


# 화면이 기대하는 오류 형식은 {"error": "..."} 하나다.
def error_response(status_code: int, message: str) -> JSONResponse:
    return JSONResponse({"error": message}, status_code=status_code)


@app.exception_handler(TourApiError)
async def on_tour_error(_: Request, exc: TourApiError):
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
