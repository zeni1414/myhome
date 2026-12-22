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
.\.venv\Scripts\python -m uvicorn app.main:app --app-dir src --reload
```

화면 (5173번), `frontend` 폴더에서:

```powershell
npm run dev
```

화면은 http://localhost:5173 , API 문서는 http://localhost:8000/docs 이다. `frontend`에서 처음에는 `npm install`을 한 번 실행한다.

## 배포 (Cloudflare)

| 구분 | 주소 |
|---|---|
| 화면 | https://myhome.genis1414.workers.dev |
| API 서버 | https://myhome-api.genis1414.workers.dev |

GitHub에 push해도 자동으로 배포되지는 않는다. 고친 뒤에는 직접 올린다.

화면은 `frontend` 폴더에서 `npm run deploy`. 처음에는 `.env.production` 파일에 `VITE_API_URL=https://myhome-api.genis1414.workers.dev` 한 줄을 적어 둔다(없으면 화면이 서버를 찾지 못한다).

서버 배포는 [backend/README.md](backend/README.md)를 본다.
