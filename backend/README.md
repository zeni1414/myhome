# myhome 백엔드 (FastAPI)

기획: [docs/BACKEND_PLAN.md](../docs/BACKEND_PLAN.md)

## 처음 한 번 (PowerShell, backend 폴더에서)

```powershell
python -m venv .venv
```

```powershell
.\.venv\Scripts\python -m pip install -r requirements-dev.txt
```

`.env.example`을 `.env`로 복사해 값을 넣는다. `.env`는 커밋하지 않는다.

## 실행

```powershell
.\.venv\Scripts\python -m uvicorn app.main:app --reload
```

`.env`를 고치면 서버를 다시 켠다.

## Supabase 연결

`.env`의 값에 따라 저장 위치가 정해진다.

| 값 | 비어 있을 때 | 넣었을 때 |
|---|---|---|
| `DATABASE_URL` | `backend/local.db` (SQLite) | Supabase PostgreSQL |
| `SUPABASE_URL` + `SUPABASE_SERVICE_KEY` | `backend/uploads/` | Supabase Storage |

- `DATABASE_URL`: 대시보드 `Connect` → **Session pooler** 주소. `[YOUR-PASSWORD]`를 DB 비밀번호로 바꾼다. 비밀번호를 모르면 `Database` → `Settings`에서 다시 정한다. 특수문자는 URL 인코딩한다.
- `SUPABASE_SERVICE_KEY`: `Project Settings` → `API Keys`의 **secret key**(`sb_secret_...`).
- 테이블은 `migrations/001_init.sql`로 만든다(`myhome` 프로젝트에는 적용했다).
- 로컬 DB에 쓴 글은 Supabase로 옮겨지지 않는다.

관리자 화면(`/admin`)은 `ADMIN_PASSWORD`를 넣어야 쓸 수 있다.

## 테스트

```powershell
.\.venv\Scripts\python -m pytest
```

테스트는 `.env`의 실제 DB와 저장소를 사용하지 않는다.
