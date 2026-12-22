# myhome: 주말 국내 관광지

| 폴더 | 내용 |
|---|---|
| `frontend/` | React + Vite 화면 (여행지, 익명 게시판, 관리자) |
| `backend/` | FastAPI 서버 (TourAPI, 게시판) |
| `docs/` | [PRD](docs/PRD.md), [백엔드 기획](docs/BACKEND_PLAN.md) |

## 로컬 실행

터미널 두 개가 필요하다. 처음 한 번의 설치 방법은 [backend/README.md](backend/README.md)를 본다.

백엔드 (8000번), `backend` 폴더에서:

```powershell
.\.venv\Scripts\python -m uvicorn app.main:app --reload
```

화면 (5173번), `frontend` 폴더에서:

```powershell
npm run dev
```

화면은 http://localhost:5173 , API 문서는 http://localhost:8000/docs 이다. `frontend`에서 처음에는 `npm install`을 한 번 실행한다.
