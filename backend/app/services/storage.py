"""첨부 사진 처리와 저장."""

import io
import uuid
from pathlib import Path

import httpx
from fastapi import HTTPException, UploadFile
from PIL import Image, ImageOps

from app.config import BACKEND_DIR, get_settings

MAX_IMAGES = 3
MAX_BYTES = 5 * 1024 * 1024
MAX_SIDE = 1600
BUCKET = "post-images"
UPLOAD_DIR = BACKEND_DIR / "uploads"
Image.MAX_IMAGE_PIXELS = 40_000_000


def process_image(file: UploadFile) -> bytes:
    """내용을 확인하고 위치 정보(EXIF)를 뺀 WebP로 다시 만든다."""
    data = file.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(422, "사진은 한 장에 5MB까지 올릴 수 있습니다.")
    try:
        with Image.open(io.BytesIO(data), formats=["JPEG", "PNG", "WEBP"]) as image:
            image = ImageOps.exif_transpose(image)
            image = image.convert("RGBA" if image.has_transparency_data else "RGB")
            image.thumbnail((MAX_SIDE, MAX_SIDE))
            out = io.BytesIO()
            image.save(out, "WEBP", quality=82, exif=b"", icc_profile=None, xmp=b"")
    except (OSError, ValueError, Image.DecompressionBombError):
        raise HTTPException(422, "JPEG, PNG, WebP 사진만 올릴 수 있습니다.") from None
    return out.getvalue()


class LocalStorage:
    def __init__(self, root: Path = UPLOAD_DIR):
        self.root = root

    def save(self, data: bytes) -> str:
        self.root.mkdir(parents=True, exist_ok=True)
        name = f"{uuid.uuid4().hex}.webp"
        (self.root / name).write_bytes(data)
        return name

    def delete(self, paths: list[str]) -> None:
        for path in paths:
            (self.root / Path(path).name).unlink(missing_ok=True)

    def url(self, path: str) -> str:
        return f"/api/uploads/{path}"


class SupabaseStorage:
    def __init__(self, url: str, key: str):
        self.base = f"{url.rstrip('/')}/storage/v1/object"
        self.headers = {"apikey": key, "Authorization": f"Bearer {key}"}

    def save(self, data: bytes) -> str:
        name = f"{uuid.uuid4().hex}.webp"
        try:
            httpx.post(
                f"{self.base}/{BUCKET}/{name}",
                content=data,
                headers={**self.headers, "Content-Type": "image/webp"},
                timeout=30,
            ).raise_for_status()
        except httpx.HTTPError:
            raise HTTPException(502, "사진을 저장하지 못했습니다.") from None
        return name

    def delete(self, paths: list[str]) -> None:
        if not paths:
            return
        try:
            httpx.request(
                "DELETE", f"{self.base}/{BUCKET}", json={"prefixes": paths}, headers=self.headers, timeout=30
            ).raise_for_status()
        except httpx.HTTPError:
            # 글 삭제 자체는 성공해야 하므로 기록만 남긴다.
            print(f"[storage] 사진을 지우지 못했습니다: {paths}")

    def url(self, path: str) -> str:
        return f"{self.base}/public/{BUCKET}/{path}"


def get_storage():
    settings = get_settings()
    if settings.supabase_url and settings.supabase_service_key:
        return SupabaseStorage(settings.supabase_url, settings.supabase_service_key)
    return LocalStorage()
