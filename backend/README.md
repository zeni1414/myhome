# myhome 백엔드 (FastAPI)

기획: [docs/BACKEND_PLAN.md](../docs/BACKEND_PLAN.md)

배포는 Cloudflare Workers(Python), 데이터와 사진은 Supabase에 저장한다. Supabase는 웹 주소(HTTPS)로 접속한다.

## 처음 한 번 (PowerShell, backend 폴더에서)

```powershell
python -m venv .venv
```

```powershell
.\.venv\Scripts\python -m pip install -r requirements-local.txt uv
```

```powershell
npm install
```

`.env.example`을 `.env`로 복사해 값을 넣는다. `.env`는 커밋하지 않는다.

## 내 컴퓨터에서 실행

```powershell
.\.venv\Scripts\python -m uvicorn app.main:app --app-dir src --reload
```

`.env`를 고치면 서버를 다시 켠다. 로컬 서버도 `.env`에 적은 실제 Supabase를 쓴다.

## 테스트

```powershell
.\.venv\Scripts\python -m pytest
```

테스트는 실제 DB·저장소·TourAPI를 사용하지 않는다.

## Supabase

- `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`(`Project Settings` → `API Keys`의 **secret key**, `sb_secret_...`)가 필요하다.
- 테이블은 `migrations/`의 SQL을 번호 순서대로 실행해 만든다(`myhome` 프로젝트에는 적용했다).
- 관리자 화면(`/admin`)은 `ADMIN_PASSWORD`를 넣어야 쓸 수 있다.

## Cloudflare Workers에 배포

Workers에 함께 올릴 부품을 먼저 내려받는다(Git Bash). Cloudflare의 `pywrangler`는 Windows에서 실패해 `scripts/vendor.sh`가 대신한다.

```bash
bash scripts/vendor.sh
```

```powershell
npx wrangler login
```

```powershell
npx wrangler deploy
```

- 비밀값(`TOUR_API_KEY`, `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`, `ADMIN_PASSWORD`, `JWT_SECRET`, `IP_HASH_SALT`)은 `npx wrangler secret put 이름`으로 넣는다. 파일에 적거나 커밋하지 않는다.
- 화면 주소는 `wrangler.jsonc`의 `ALLOWED_ORIGINS`에 적는다.
- 배포 전에 로컬 Workers로 확인하려면 `npx wrangler dev`를 실행한다.
- 무료 요금제는 계산 시간이 짧다. 화면을 거치지 않고 1600px보다 큰 사진을 API로 직접 보내면 503 오류가 난다.
