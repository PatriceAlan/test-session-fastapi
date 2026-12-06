import pytest
from fastapi.testclient import TestClient

from test_session_fastapi.config import settings


def make_site_payload(
    name: str = "Siège Paris",
    latitude: str = "48.8566",
    longitude: str = "2.3522",
) -> dict:
    return {
        "name": name,
        "address": {
            "street_number": "12",
            "street_name": "rue de Rivoli",
            "post_code": "75001",
            "city": "Paris",
        },
        "coordinates": {
            "latitude": latitude,
            "longitude": longitude,
        },
    }


def create_session(client: TestClient, name: str = "Session Paris") -> str:
    res = client.post("/sessions", json={"name": name})
    assert res.status_code == 201
    return res.json()["code"]


def test_list_session_sites_empty(client: TestClient) -> None:
    code = create_session(client)
    response = client.get(f"/sessions/{code}/sites")

    assert response.status_code == 200
    assert response.json() == {
        "itemCount": 0,
        "totalItemCount": 0,
        "items": [],
    }


def test_list_sites_unknown_session(client: TestClient) -> None:
    response = client.get("/sessions/NOPE1/sites")

    assert response.status_code == 404
    assert "detail" in response.json()


def test_create_and_list_site(client: TestClient) -> None:
    code = create_session(client)
    payload = make_site_payload()

    create_res = client.post(f"/sessions/{code}/sites", json=payload)
    assert create_res.status_code == 201
    created = create_res.json()
    assert isinstance(created["id"], int)
    assert created["name"] == payload["name"]
    assert created["address"] == payload["address"]
    assert created["coordinates"] == payload["coordinates"]

    list_res = client.get(f"/sessions/{code}/sites")
    assert list_res.status_code == 200
    assert list_res.json() == {
        "itemCount": 1,
        "totalItemCount": 1,
        "items": [created],
    }


@pytest.mark.parametrize("invalid_name", ["", "ab", "   ", "a" * 256])
def test_create_site_invalid_name(
    client: TestClient, invalid_name: str
) -> None:
    code = create_session(client)
    response = client.post(
        f"/sessions/{code}/sites",
        json=make_site_payload(name=invalid_name),
    )

    assert response.status_code == 422
    assert "detail" in response.json()


@pytest.mark.parametrize(
    ("lat", "lon"),
    [("abc", "2.35"), ("95.0", "2.35"), ("48.85", "200.0")],
)
def test_create_site_invalid_coordinates(
    client: TestClient, lat: str, lon: str
) -> None:
    code = create_session(client)
    response = client.post(
        f"/sessions/{code}/sites",
        json=make_site_payload(latitude=lat, longitude=lon),
    )

    assert response.status_code == 422
    assert "detail" in response.json()


def test_create_site_default_limit_of_10(client: TestClient) -> None:
    code = create_session(client)

    for i in range(10):
        res = client.post(
            f"/sessions/{code}/sites",
            json=make_site_payload(name=f"Site {i + 1}"),
        )
        assert res.status_code == 201

    res_11 = client.post(
        f"/sessions/{code}/sites",
        json=make_site_payload(name="Site 11"),
    )
    assert res_11.status_code == 409
    assert "detail" in res_11.json()


def test_create_site_limit_is_configurable(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "max_sites_per_session", 2)
    code = create_session(client)

    assert client.post(f"/sessions/{code}/sites", json=make_site_payload(name="Site 1")).status_code == 201
    assert client.post(f"/sessions/{code}/sites", json=make_site_payload(name="Site 2")).status_code == 201

    res_3 = client.post(f"/sessions/{code}/sites", json=make_site_payload(name="Site 3"))
    assert res_3.status_code == 409
    assert "2" in res_3.json()["detail"]


def test_delete_site(client: TestClient) -> None:
    code = create_session(client)
    site_id = client.post(
        f"/sessions/{code}/sites", json=make_site_payload()
    ).json()["id"]

    delete_res = client.delete(f"/sessions/{code}/sites/{site_id}")
    assert delete_res.status_code == 204

    list_res = client.get(f"/sessions/{code}/sites")
    assert list_res.json()["totalItemCount"] == 0


def test_delete_site_wrong_session_returns_404(client: TestClient) -> None:
    code_a = create_session(client, "Session A")
    code_b = create_session(client, "Session B")
    site_id = client.post(
        f"/sessions/{code_a}/sites", json=make_site_payload()
    ).json()["id"]

    res = client.delete(f"/sessions/{code_b}/sites/{site_id}")
    assert res.status_code == 404
    assert "detail" in res.json()

    # Le site existe toujours dans la session A
    assert client.get(f"/sessions/{code_a}/sites").json()["totalItemCount"] == 1


def test_delete_site_not_found(client: TestClient) -> None:
    code = create_session(client)
    response = client.delete(f"/sessions/{code}/sites/999")

    assert response.status_code == 404
    assert "detail" in response.json()