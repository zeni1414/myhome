import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.places import short_region
from app.services.tour_api import TourApi, get_tour_api


def ok(items, total):
    body = {"items": {"item": items} if items else "", "totalCount": total}
    return httpx.Response(200, json={"response": {"header": {"resultCode": "0000"}, "body": body}})


ITEM = {
    "contentid": "1", "contenttypeid": "12", "title": " 테스트 ", "addr1": "충청북도 청주시",
    "firstimage": "http://x/a.jpg", "overview": "첫 줄<br>둘째 &amp; 줄",
}


@pytest.fixture
def calls():
    return []


@pytest.fixture
def client(calls):
    def handler(request: httpx.Request):
        operation = request.url.path.rsplit("/", 1)[-1]
        params = dict(request.url.params)
        calls.append((operation, params))
        if operation == "ldongCode2":
            return ok([{"code": "26", "name": "부산광역시"}], 1)
        if params.get("keyword") == "없음" or params.get("contentId") == "999":
            return ok([], 0)
        return ok([ITEM], 30)

    tour = TourApi("secret-key", transport=httpx.MockTransport(handler))
    app.dependency_overrides[get_tour_api] = lambda: tour
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_list_is_converted_and_cached(client, calls):
    first = client.get("/api/places").json()
    client.get("/api/places")
    assert first["total"] == 30
    assert first["items"][0] == {
        "id": "1", "name": "테스트", "region": "충북", "category": "관광지", "address": "충청북도 청주시",
        "tel": "", "image": "https://x/a.jpg", "description": "첫 줄\n둘째 & 줄",
    }
    assert [c[0] for c in calls] == ["areaBasedList2"]


def test_region_keyword_uses_region_code(client, calls):
    client.get("/api/places", params={"keyword": "부산", "page": 2})
    operation, params = calls[-1]
    assert operation == "areaBasedList2"
    assert params["lDongRegnCd"] == "26" and params["pageNo"] == "2"


def test_other_keyword_searches_by_name(client, calls):
    assert client.get("/api/places", params={"keyword": "없음"}).json() == {"items": [], "total": 0}
    assert calls[-1][0] == "searchKeyword2"


def test_detail_and_not_found(client):
    assert client.get("/api/places/1").json()["name"] == "테스트"
    response = client.get("/api/places/999")
    assert response.status_code == 404 and "error" in response.json()


def test_invalid_input(client):
    for url in ("/api/places?page=0", "/api/places/abc"):
        response = client.get(url)
        assert response.status_code == 422 and "error" in response.json()


@pytest.mark.parametrize(
    "upstream, message",
    [
        (httpx.Response(403, json={"OpenAPI_ServiceResponse": {"cmmMsgHeader": {"errMsg": "BAD_KEY"}}}), "BAD_KEY"),
        (httpx.Response(200, text="<a><returnAuthMsg>XML_ERROR</returnAuthMsg></a>"), "XML_ERROR"),
    ],
)
def test_upstream_errors(upstream, message):
    tour = TourApi("secret-key", transport=httpx.MockTransport(lambda request: upstream))
    app.dependency_overrides[get_tour_api] = lambda: tour
    response = TestClient(app).get("/api/places")
    app.dependency_overrides.clear()
    assert response.status_code == 502 and response.json() == {"error": message}


def test_connection_error_does_not_leak_key():
    def fail(request):
        raise httpx.ConnectError(str(request.url), request=request)

    app.dependency_overrides[get_tour_api] = lambda: TourApi("secret-key", transport=httpx.MockTransport(fail))
    response = TestClient(app).get("/api/places")
    app.dependency_overrides.clear()
    assert response.status_code == 502 and "secret-key" not in response.text


def test_missing_key():
    app.dependency_overrides[get_tour_api] = lambda: TourApi("")
    response = TestClient(app).get("/api/places")
    app.dependency_overrides.clear()
    assert response.status_code == 500 and "TOUR_API_KEY" in response.json()["error"]


def test_short_region():
    assert [short_region(n) for n in ("서울특별시", "전북특별자치도", "경상남도", "경기도")] == ["서울", "전북", "경남", "경기"]
