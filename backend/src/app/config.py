from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8-sig",
        env_ignore_empty=True,
        extra="ignore",
    )

    tour_api_key: str = ""
    # 쉼표로 여러 주소를 적는다.
    allowed_origins: str = "http://localhost:5173"

    # 게시판 데이터와 첨부 사진을 저장하는 Supabase
    supabase_url: str = ""
    supabase_service_key: str = ""

    admin_password: str = ""
    jwt_secret: str = ""
    ip_hash_salt: str = ""

    @property
    def origins(self) -> list[str]:
        return [o.strip().rstrip("/") for o in self.allowed_origins.split(",") if o.strip()]


def worker_values() -> dict:
    """Cloudflare Workers에서는 설정값이 .env 파일 대신 Worker의 변수·비밀값으로 들어온다."""
    try:
        from workers import env
    except ImportError:
        return {}
    values = {name: getattr(env, name.upper(), None) for name in Settings.model_fields}
    return {name: str(value) for name, value in values.items() if value}


@lru_cache
def get_settings() -> Settings:
    return Settings(**worker_values())
