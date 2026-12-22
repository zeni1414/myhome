import os

# 테스트는 .env의 실제 DB·저장소·인증키를 절대 쓰지 않는다.
os.environ.update(
    DATABASE_URL="sqlite://",
    SUPABASE_URL="http://unused.invalid",
    SUPABASE_SERVICE_KEY="unused",
    TOUR_API_KEY="unused",
    ADMIN_PASSWORD="admin-test-pw",
    JWT_SECRET="test-jwt-secret-at-least-32-bytes-long",
    IP_HASH_SALT="test-salt",
)
