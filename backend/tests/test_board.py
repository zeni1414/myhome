import io

import httpx
import pytest
from fakes import MemoryDb, MemoryStorage
from fastapi.testclient import TestClient
from PIL import Image

from app.db import get_db
from app.main import app
from app.services.storage import get_storage
from app.services.tour_api import TourApi, get_tour_api


def tour_handler(request):
    body = {"items": {"item": [{"contentid": "1", "title": "테스트 여행지"}]}, "totalCount": 1}
    return httpx.Response(200, json={"response": {"header": {"resultCode": "0000"}, "body": body}})


@pytest.fixture
def db():
    return MemoryDb()


@pytest.fixture
def uploads():
    return MemoryStorage()


@pytest.fixture
def client(db, uploads):
    tour = TourApi("k", transport=httpx.MockTransport(tour_handler))
    app.dependency_overrides = {
        get_db: lambda: db,
        get_storage: lambda: uploads,
        get_tour_api: lambda: tour,
    }
    test_client = TestClient(app)
    test_client.db = db
    yield test_client
    app.dependency_overrides.clear()


def png(color="red"):
    out = io.BytesIO()
    Image.new("RGB", (2000, 1000), color).save(out, "PNG")
    return ("images", ("a.png", out.getvalue(), "image/png"))


FORM = {"category": "review", "password": "1234", "title": "제목", "content": "내용"}


def write(client, files=None, **over):
    client.db.tables.pop("rate_events", None)
    return client.post("/api/posts", data=FORM | over, files=files)


def test_post_lifecycle(client, uploads):
    created = write(client, files=[png()], place_id="1")
    assert created.status_code == 201, created.text
    post = created.json()
    assert post["nickname"] == "익명" and post["place_name"] == "테스트 여행지" and post["has_image"]
    assert "password" not in created.text
    saved = next(iter(uploads.files))
    with Image.open(io.BytesIO(uploads.files[saved])) as image:
        assert image.format == "WEBP" and image.size == (1600, 800)

    listed = client.get("/api/posts", params={"category": "review", "keyword": "제", "place_id": "1"}).json()
    assert listed["total"] == 1
    assert client.get("/api/posts", params={"category": "free"}).json()["total"] == 0
    assert client.get("/api/posts", params={"keyword": "%"}).json()["total"] == 0

    url = f"/api/posts/{post['id']}"
    edit = FORM | {"title": "새 제목", "password": "wrong"}
    assert client.patch(url, data=edit).status_code == 403
    edited = client.patch(url, data=edit | {"password": "1234"}, files=[png("blue")]).json()
    assert edited["title"] == "새 제목" and len(edited["images"]) == 1 and saved not in uploads.files

    assert client.post(f"{url}/delete", json={"password": "1234"}).status_code == 200
    assert client.get(url).status_code == 404 and not uploads.files


def test_validation_and_limits(client):
    assert write(client, title=" ").status_code == 422
    assert write(client, password="1").status_code == 422
    assert write(client, website="spam").status_code == 422
    assert write(client, files=[png()] * 4).status_code == 422
    assert write(client, files=[("images", ("a.png", b"not an image", "image/png"))]).status_code == 422
    assert write(client).status_code == 201
    assert client.post("/api/posts", data=FORM).status_code == 429


def test_wrong_password_is_blocked_after_five_tries(client):
    post_id = write(client).json()["id"]
    codes = [client.post(f"/api/posts/{post_id}/delete", json={"password": "nope"}).status_code for _ in range(6)]
    assert codes == [403] * 5 + [429]


def test_comments_and_likes(client):
    url = f"/api/posts/{write(client).json()['id']}"
    comment = client.post(f"{url}/comments", json={"password": "abcd", "content": "댓글"}).json()
    assert client.get(url).json()["comment_count"] == 1
    assert client.patch(f"/api/comments/{comment['id']}", json={"password": "abcd", "content": "수정"}).status_code == 200
    assert client.get(url).json()["comments"][0]["content"] == "수정"
    client.post(f"/api/comments/{comment['id']}/delete", json={"password": "abcd"})
    assert client.get(url).json()["comment_count"] == 0

    voter = {"client_id": "client-0001"}
    assert client.post(f"{url}/like", json=voter).json() == {"liked": True, "like_count": 1}
    assert client.get(url, params=voter).json()["liked"]
    assert client.post(f"{url}/like", json=voter).json() == {"liked": False, "like_count": 0}


def test_reports_and_admin(client, monkeypatch):
    post_id = write(client).json()["id"]
    report = {"target_type": "post", "target_id": post_id, "reason": "ad"}
    assert client.post("/api/reports", json=report).status_code == 201
    assert client.post("/api/reports", json=report).status_code == 409
    # 다른 사람 4명이 더 신고하면 숨겨진다.
    for n in range(4):
        monkeypatch.setattr("app.routers.reports.hash_ip", lambda request, n=n: f"other-{n}")
        assert client.post("/api/reports", json=report).status_code == 201
    assert client.get(f"/api/posts/{post_id}").status_code == 404

    assert client.get("/api/admin/reports").status_code == 401
    assert client.post("/api/admin/login", json={"password": "bad"}).status_code == 403
    token = client.post("/api/admin/login", json={"password": "admin-test-pw"}).json()["token"]
    auth = {"Authorization": f"Bearer {token}"}
    item = client.get("/api/admin/reports", headers=auth).json()["items"][0]
    assert item["count"] == 5 and item["status"] == "hidden"
    client.patch(f"/api/admin/posts/{post_id}", json={"action": "restore"}, headers=auth)
    assert client.get(f"/api/posts/{post_id}").status_code == 200
    assert client.get("/api/admin/reports", headers=auth).json()["total"] == 0
    client.patch(f"/api/admin/posts/{post_id}", json={"action": "delete"}, headers=auth)
    assert client.get(f"/api/posts/{post_id}").status_code == 404


def test_ready_photo_is_kept_and_location_is_removed(client, uploads):
    def jpeg(**options):
        out = io.BytesIO()
        Image.new("RGB", (800, 600), "red").save(out, "JPEG", **options)
        return out.getvalue()

    ready = jpeg()
    assert write(client, files=[("images", ("a.jpg", ready, "image/jpeg"))]).status_code == 201
    assert list(uploads.files.values()) == [ready]

    exif = Image.Exif()
    exif[0x010F] = "camera"
    uploads.files.clear()
    assert write(client, files=[("images", ("b.jpg", jpeg(exif=exif), "image/jpeg"))]).status_code == 201
    with Image.open(io.BytesIO(next(iter(uploads.files.values())))) as image:
        assert image.format == "WEBP" and not image.getexif()
