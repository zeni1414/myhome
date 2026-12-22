# 백엔드 기획서: FastAPI + 익명 게시판

> 작성 2026-12-22. 화면 요구사항은 [PRD](PRD.md), TourAPI 구조는 [api-preview.html](api-preview.html)을 따른다.

## 1. 목표

- 지금 만든 화면(갈색 도로 표지판 디자인)을 그대로 두고, 뒤에 Python **FastAPI** 서버를 붙인다.
- 관광정보(TourAPI) 호출을 FastAPI로 옮긴다.
- 로그인 없이 쓰는 **익명 게시판**을 새로 만든다.

## 2. 결정 사항

| 항목 | 결정 |
|---|---|
| 게시판 형태 | 자유 게시판 하나. 글에 여행지를 선택해 연결할 수 있고, 여행지 상세 화면에 관련 글을 보여 준다 |
| 말머리 | 후기 · 질문 · 추천 · 자유 |
| 작성자 | 닉네임 입력, 비우면 "익명" |
| 수정·삭제 | 글·댓글마다 정한 비밀번호로 확인 |
| 기능 | 댓글, 공감, 신고, 관리자 삭제, 사진 첨부(글당 3장, 장당 5MB) |
| 관리자 | 관리자 비밀번호 + 간단한 관리 화면 |
| 찜 | 지금처럼 브라우저(localStorage)에 저장. 서버에 두지 않음 |
| 배포 | 화면 Cloudflare Workers(정적 파일), API 서버 Cloudflare Workers(Python), DB·사진 Supabase |

## 3. 전체 구조

```
브라우저 (React, Cloudflare 정적 파일)
   │  HTTPS  /api/...
   ▼
FastAPI (Workers) ─────► 한국관광공사 TourAPI
   │
   ├──► Supabase PostgreSQL  (글, 댓글, 공감, 신고)
   └──► Supabase Storage     (첨부 사진)
```

- 인증키와 DB 접속 정보는 FastAPI 서버에만 둔다. 브라우저는 Supabase에 직접 접속하지 않는다.
- 로컬에서는 Vite의 `/api` 프록시가 `http://localhost:8000`으로 넘긴다.
- 배포에서는 `VITE_API_URL`(Workers 주소)로 호출하고, FastAPI는 화면 주소만 CORS로 허용한다.

## 4. 화면 설계

디자인 토큰(표지 갈색, 아스팔트 회색, 안전 노랑, Black Han Sans / IBM Plex Sans KR)과 기존 모양(`.sign-panel`, `.tabs`, `.pill`, `.notice`, `.card`, `.plate`)을 그대로 쓴다.

| 화면 | 주소 | 내용 |
|---|---|---|
| 여행지 목록 | `/` | 지금과 같음 |
| 여행지 상세 | `/places/:id` | 지금 내용 + "이 여행지의 이야기" 최근 글 3개, "글쓰기" 버튼 |
| 게시판 목록 | `/board` | 말머리 탭, 제목 검색, 글 목록, "더 보기", "글쓰기" |
| 글 상세 | `/board/:id` | 본문, 사진, 연결된 여행지, 공감, 신고, 수정·삭제, 댓글 |
| 글쓰기·수정 | `/board/new`, `/board/:id/edit` | 말머리, 닉네임, 비밀번호, 제목, 내용, 여행지 선택, 사진 |
| 관리자 | `/admin` | 로그인, 신고 목록, 숨김·복구·삭제 |

- 상단 바에 **여행지 / 게시판** 메뉴를 추가한다.
- 게시판 목록은 카드 대신 한 줄 목록으로 한다. 말머리는 `.plate` 모양, 오른쪽에 공감·댓글 수를 둔다.
- 화면 주소가 늘어나므로 `react-router`를 도입한다.
- 로딩·실패("다시 시도")·빈 목록 화면은 여행지 목록과 같은 방식으로 한다.
- 폭 600px 이하에서도 깨지지 않게 한다.

## 5. 데이터 설계

### 5.1 여행지 (DB에 저장하지 않음)

서버가 TourAPI 응답을 **지금 화면이 쓰는 모양**으로 바꿔서 내려준다. 변환 코드는 `src/data/tours.js`에서 서버로 옮긴다.

| 필드 | TourAPI | 설명 |
|---|---|---|
| `id` | `contentid` | 문자열 |
| `name` | `title` | 비면 "이름 없는 여행지" |
| `region` | `addr1` 첫 단어 | "서울특별시" → "서울" |
| `category` | `contenttypeid` | "관광지" 등 |
| `address` | `addr1` | |
| `tel` | `tel` | |
| `image` | `firstimage` | `https://`로 변환 |
| `description` | `overview` | 상세에서만. HTML 제거 |

필드 이름이 같으므로 `PlaceCard`, `PlaceDetail`, 저장된 찜 목록은 고치지 않아도 된다.

### 5.2 게시판 테이블

**posts**

| 컬럼 | 타입 | 설명 |
|---|---|---|
| `id` | bigint PK | |
| `category` | text | `review` 후기 / `question` 질문 / `recommend` 추천 / `free` 자유 |
| `nickname` | varchar(20) | 기본값 "익명" |
| `password_hash` | text | 원문은 저장하지 않음 |
| `title` | varchar(100) | 필수 |
| `content` | text | 필수, 5,000자 이내, 일반 글자만 |
| `place_id` | text, null | 연결한 여행지의 `contentid` |
| `place_name` | text, null | 작성 시점의 여행지 이름 |
| `like_count`, `comment_count`, `report_count` | int | 목록 조회용 합계 |
| `status` | text | `visible` / `hidden` / `deleted` |
| `ip_hash` | text | 도배 방지용 |
| `created_at`, `updated_at` | timestamptz | |

**comments**: `id`, `post_id`(FK), `nickname`, `password_hash`, `content`(1,000자), `report_count`, `status`, `ip_hash`, `created_at`

**post_images**: `id`, `post_id`(FK), `path`(Storage 경로), `position`(1~3), `created_at`

**post_likes**: `post_id`(FK), `voter_hash`, `created_at` — (`post_id`, `voter_hash`)는 중복 불가

**reports**: `id`, `target_type`(`post`/`comment`), `target_id`, `reason`(광고·욕설·개인정보·기타), `detail`(200자), `reporter_hash`, `resolved`, `created_at` — 같은 사람이 같은 대상을 두 번 신고할 수 없음

## 6. API 설계

- 모든 주소는 `/api`로 시작한다.
- 목록 응답: `{ "items": [...], "total": 123 }`
- 오류 응답: `{ "error": "사람이 읽을 수 있는 메시지" }` (지금 화면과 같은 형식. FastAPI 기본 `detail` 형식은 바꿔 준다)

### 6.1 여행지

| 메서드 | 주소 | 설명 |
|---|---|---|
| GET | `/api/places?keyword=&page=1&size=12` | 지역 이름이면 지역 목록, 아니면 이름 검색 |
| GET | `/api/places/{id}` | 상세(설명 포함) |

### 6.2 게시판

| 메서드 | 주소 | 설명 |
|---|---|---|
| GET | `/api/posts?category=&keyword=&place_id=&page=1&size=20` | 목록(최신순). 항목: 말머리, 제목, 닉네임, 작성일, 공감·댓글 수, 사진 유무, 여행지 이름 |
| POST | `/api/posts` | 글쓰기. `multipart/form-data`, 사진 `images` 최대 3개 |
| GET | `/api/posts/{id}` | 글, 사진 주소, 댓글 |
| PATCH | `/api/posts/{id}` | 수정(비밀번호, 남길 사진 id, 새 사진) |
| POST | `/api/posts/{id}/delete` | 삭제(비밀번호) |
| POST | `/api/posts/{id}/like` | 공감 켜기·끄기 |
| POST | `/api/posts/{id}/comments` | 댓글 쓰기 |
| PATCH | `/api/comments/{id}` | 댓글 수정(비밀번호) |
| POST | `/api/comments/{id}/delete` | 댓글 삭제(비밀번호) |
| POST | `/api/reports` | 글·댓글 신고 |

### 6.3 관리자

| 메서드 | 주소 | 설명 |
|---|---|---|
| POST | `/api/admin/login` | 관리자 비밀번호 확인 후 2시간짜리 토큰 발급 |
| GET | `/api/admin/reports` | 처리하지 않은 신고 목록 |
| PATCH | `/api/admin/{posts\|comments}/{id}` | 숨김·복구·삭제 |

`GET /health`는 서버 상태 확인용이다.

## 7. 익명 게시판 규칙과 보안

| 위험 | 대책 |
|---|---|
| 비밀번호 유출 | 4자 이상, argon2로 해시. 응답에 해시를 넣지 않음 |
| 비밀번호 무작위 대입 | 글당·IP당 5회 틀리면 10분 차단 (관리자 로그인도 동일) |
| 도배 | IP당 글 1분 1개, 댓글 10초 1개. 화면에 보이지 않는 함정 입력칸 |
| 공감 중복 | IP + 브라우저 임의 ID의 해시로 확인 (완전히 막지는 못함) |
| 작성자 추적 | IP 원문은 저장하지 않고 비밀값을 섞은 해시만 저장, 30일 뒤 삭제 |
| 사진 속 위치 정보 | 서버에서 다시 인코딩해 촬영 위치 등 EXIF 제거, 긴 변 1600px로 축소 |
| 위장 파일 | 확장자가 아니라 내용으로 JPEG·PNG·WebP만 허용 |
| 스크립트 삽입 | 본문은 일반 글자로만 표시 (`dangerouslySetInnerHTML` 금지) |
| DB 직접 접근 | Supabase 모든 테이블에 RLS를 켜고 공개 정책을 만들지 않음 |
| 부적절한 글 | 신고 5회 누적 시 자동 숨김, 관리자가 확인 후 복구 또는 삭제 |

- 삭제는 `status`만 바꾼다. 첨부 사진 파일은 Storage에서 바로 지운다.
- 비밀번호를 잊으면 본인은 수정·삭제할 수 없다. 글쓰기 화면에 안내한다.

## 8. 기술 구성

| 용도 | 선택 |
|---|---|
| 서버 | FastAPI. 배포는 Cloudflare Workers(Python), 로컬은 Uvicorn |
| 검증·설정 | Pydantic, pydantic-settings |
| DB | Supabase PostgreSQL을 REST(HTTPS)로 호출. Workers에서는 DB 드라이버를 쓸 수 없다. 테이블 변경은 `migrations/`의 SQL로 관리 |
| 외부 호출 | httpx |
| 사진 | Pillow, python-multipart, Supabase Storage |
| 보안 | argon2-cffi, PyJWT |
| 테스트 | pytest |

```
backend/
  src/worker.py      # Workers 시작점, 하루 한 번 정리
  src/app/
    main.py          # 앱, CORS, 오류 형식
    config.py        # 환경 변수
    db.py  schemas.py
    routers/         # places.py, posts.py, comments.py, reports.py, admin.py
    services/        # tour_api.py, storage.py, security.py
  migrations/
  tests/
  pyproject.toml  wrangler.jsonc   # Workers 배포 설정
  requirements-local.txt
  .env.example
```

TourAPI 응답은 서버 메모리에 캐시한다(목록 1시간, 상세·지역 코드 24시간). 하루 1,000건 한도를 아끼기 위한 것이며, 서버가 다시 켜지면 비워진다.

### 환경 변수

| 위치 | 이름 |
|---|---|
| FastAPI(Workers) | `TOUR_API_KEY`, `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`, `ADMIN_PASSWORD`, `JWT_SECRET`, `IP_HASH_SALT`, `ALLOWED_ORIGINS` |
| 화면(빌드할 때) | `VITE_API_URL` |

값은 `.env`(커밋 금지)와 각 서비스의 설정 화면에 직접 넣는다.

## 9. 개발 단계

| 단계 | 할 일 | 끝났다는 기준 |
|---|---|---|
| 1 | FastAPI 뼈대, `/health`, 여행지 API | 지금 화면이 FastAPI를 통해 똑같이 동작 |
| 2 | 기존 중간 서버(`server/`, `functions/`, Vite 플러그인) 제거 | Vite는 `/api` 프록시만 남음 |
| 3 | Supabase 연결, 테이블, 글·댓글 API | `/docs`에서 작성·수정·삭제 가능, 테스트 통과 |
| 4 | 게시판 화면, 라우터 | 목록 → 글쓰기 → 상세 → 댓글 흐름 동작 |
| 5 | 사진 첨부, 공감, 여행지 연결 | 여행지 상세에 관련 글 표시 |
| 6 | 신고, 관리자 화면, 도배 방지 | 신고한 글을 관리자가 숨김 처리 |
| 7 | Cloudflare(Workers·Pages) 배포 | 배포 주소에서 전체 흐름 확인 |

**진행 상황(2026-12-22):** 1~6단계 구현. Supabase 프로젝트 `myhome`(서울)에 테이블과 사진 저장소를 만들었고, `backend/.env`에 접속 정보를 넣으면 연결된다. 7단계(배포)도 마쳤다. 화면 https://myhome.genis1414.workers.dev (Pages가 합쳐진 Workers 정적 파일 방식), API https://myhome-api.genis1414.workers.dev . API Worker는 `placement`로 서울 근처에서 실행한다(먼 곳에서는 TourAPI 연결이 자주 실패했다).

## 10. 무료 요금제에서 알아둘 점

아래 수치는 바뀔 수 있으니 가입할 때 확인한다.

- **Cloudflare Workers 무료:** 하루 10만 요청. 요청당 계산 시간 제한(10ms)이 짧아, 비밀번호 확인이나 사진 처리에서 초과하면 유료(월 5달러)가 필요할 수 있다.
- **Supabase 무료:** DB 500MB, 저장 공간 1GB 수준. 일주일가량 사용이 없으면 프로젝트가 일시 정지될 수 있다. 사진을 약 300KB로 줄이면 3,000장 안팎이다.
- **메모리:** Workers는 128MB라서 화면이 사진을 1600px로 줄여 올리고, 서버는 1,600만 화소까지만 받는다.

## 11. 이번에 만들지 않는 것

회원가입·로그인, 대댓글, 알림, 서버 찜 저장, 지도, 결제.

## 12. 확인이 필요한 값

아래는 따로 정하지 않아 임시로 넣은 값이다. 바꾸고 싶으면 개발 전에 알려 준다.

- 글자 수: 닉네임 20, 제목 100, 본문 5,000, 댓글 1,000
- 비밀번호 최소 4자
- 신고 5회 누적 시 자동 숨김
- IP 해시 보관 30일
- 대댓글 없음, 정렬은 최신순만
