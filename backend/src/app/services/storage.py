"""첨부 사진 처리와 저장."""

import io
import uuid

import httpx
from fastapi import HTTPException, UploadFile
from PIL import Image, ImageOps

from app.config import get_settings

MAX_IMAGES = 3
MAX_BYTES = 5 * 1024 * 1024
MAX_SIDE = 1600
BUCKET = "post-images"
# Workers의 메모리(128MB) 안에서 풀 수 있는 크기. 화면이 올리기 전에 1600px로 줄여 보낸다.
Image.MAX_IMAGE_PIXELS = 16_000_000


def is_ready(image: Image.Image) -> bool:
    """크기가 작고 부가 정보가 없는 WebP·JPEG는 그대로 저장해도 된다."""
    return (
        image.format in ("WEBP", "JPEG")
        and max(image.size) <= MAX_SIDE
        and not getattr(image, "is_animated", False)
        and not {"exif", "xmp", "comment"} & image.info.keys()
    )


async def process_image(file: UploadFile) -> bytes:
    """내용을 확인하고, 필요하면 위치 정보(EXIF)를 뺀 작은 WebP로 다시 만든다.

    화면이 이미 줄여 보낸 사진은 다시 압축하지 않는다(Workers의 계산 시간 제한 때문).
    """
    data = await file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(422, "사진은 한 장에 5MB까지 올릴 수 있습니다.")
    try:
        with Image.open(io.BytesIO(data), formats=["JPEG", "PNG", "WEBP"]) as image:
            if image.width * image.height > Image.MAX_IMAGE_PIXELS:
                raise HTTPException(422, "사진의 크기(가로x세로)가 너무 큽니다.")
            if is_ready(image):
                return data
            image = ImageOps.exif_transpose(image)
            image = image.convert("RGBA" if image.has_transparency_data else "RGB")
            image.thumbnail((MAX_SIDE, MAX_SIDE))
            out = io.BytesIO()
            image.save(out, "WEBP", quality=82, exif=b"", icc_profile=None, xmp=b"")
    except (OSError, ValueError, Image.DecompressionBombError):
        raise HTTPException(422, "JPEG, PNG, WebP 사진만 올릴 수 있습니다.") from None
    return out.getvalue()


class SupabaseStorage:
    def __init__(self, url: str, key: str):
        self.base = f"{url.rstrip('/')}/storage/v1/object"
        self.headers = {"apikey": key, "Authorization": f"Bearer {key}"}

    async def _send(self, method: str, url: str, headers: dict | None = None, **kwargs) -> None:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.request(method, url, headers=self.headers | (headers or {}), **kwargs)
        response.raise_for_status()

    async def save(self, data: bytes) -> str:
        extension, mime = ("jpg", "image/jpeg") if data.startswith(b"\xff\xd8") else ("webp", "image/webp")
        name = f"{uuid.uuid4().hex}.{extension}"
        try:
            await self._send("POST", f"{self.base}/{BUCKET}/{name}", {"Content-Type": mime}, content=data)
        except httpx.HTTPError:
            raise HTTPException(502, "사진을 저장하지 못했습니다.") from None
        return name

    async def delete(self, paths: list[str]) -> None:
        if not paths:
            return
        try:
            await self._send("DELETE", f"{self.base}/{BUCKET}", json={"prefixes": paths})
        except httpx.HTTPError:
            # 글 삭제 자체는 성공해야 하므로 기록만 남긴다.
            print(f"[storage] 사진을 지우지 못했습니다: {paths}")

    def url(self, path: str) -> str:
        return f"{self.base}/public/{BUCKET}/{path}"


async def get_storage() -> SupabaseStorage:
    settings = get_settings()
    if not (settings.supabase_url and settings.supabase_service_key):
        raise HTTPException(500, "서버에 SUPABASE_URL과 SUPABASE_SERVICE_KEY가 설정되어 있지 않습니다.")
    return SupabaseStorage(settings.supabase_url, settings.supabase_service_key)
