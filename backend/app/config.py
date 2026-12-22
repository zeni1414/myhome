from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[1]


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

    # 비워 두면 내 컴퓨터의 SQLite 파일을 쓴다. Supabase는 Session pooler 주소를 넣는다.
    database_url: str = f"sqlite:///{(BACKEND_DIR / 'local.db').as_posix()}"
    # 둘 다 있으면 사진을 Supabase Storage에, 없으면 backend/uploads에 저장한다.
    supabase_url: str = ""
    supabase_service_key: str = ""

    admin_password: str = ""
    jwt_secret: str = ""
    ip_hash_salt: str = ""

    @property
    def origins(self) -> list[str]:
        return [o.strip().rstrip("/") for o in self.allowed_origins.split(",") if o.strip()]

    @property
    def sqlalchemy_url(self) -> str:
        # Supabase가 보여 주는 postgresql:// 주소를 psycopg 드라이버용으로 바꾼다.
        for prefix in ("postgresql://", "postgres://"):
            if self.database_url.startswith(prefix):
                return "postgresql+psycopg://" + self.database_url[len(prefix):]
        return self.database_url


@lru_cache
def get_settings() -> Settings:
    return Settings()
