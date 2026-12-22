# myhome 백엔드 (FastAPI)

기획: [docs/BACKEND_PLAN.md](../docs/BACKEND_PLAN.md)

## 처음 한 번 (PowerShell, backend 폴더에서)

```powershell
python -m venv .venv
```

```powershell
.\.venv\Scripts\python -m pip install -r requirements-dev.txt
```

인증키는 `backend/.env` 또는 프로젝트 루트의 `.env.local`에 `TOUR_API_KEY=` 뒤에 넣는다.

## 실행

```powershell
.\.venv\Scripts\python -m uvicorn app.main:app --reload
```

- API 문서: http://localhost:8000/docs
- 화면은 프로젝트 루트에서 `npm run dev` (`/api` 요청이 8000번으로 전달된다)
- 인증키를 바꾸면 서버를 다시 켠다.

## 테스트

```powershell
.\.venv\Scripts\python -m pytest
```
