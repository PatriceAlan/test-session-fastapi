import re

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from test_session_fastapi.models import EligibilitySite

CODE_PATTERN = re.compile(r"^[A-Z0-9]{5}$")


def test_list_sessions_empty(client: TestClient) -> None:
    response = client.get("/sessions")

    assert response.status_code == 200
    assert response.json() == {
        "itemCount": 0,
        "totalItemCount": 0,
        "items": [],
    }


def test_create_and_get_session(client: TestClient) -> None:
    create_res = client.post("/sessions", json={"name": "Déploiement Paris"})

    assert create_res.status_code == 201
    data = create_res.json()
    assert CODE_PATTERN.match(data["code"])
    assert data["name"] == "Déploiement Paris"
    assert "dateCreated" in data

    get_res = client.get(f"/sessions/{data['code']}")
    assert get_res.status_code == 200
    assert get_res.json() == data


@pytest.mark.parametrize("name", ["abc", "a" * 255])
def test_create_session_boundary_lengths(client: TestClient, name: str) -> None:
    response = client.post("/sessions", json={"name": name})
    assert response.status_code == 201


@pytest.mark.parametrize("invalid_name", ["", "ab", "   ", "a" * 256])
def test_create_session_invalid_name(
    client: TestClient, invalid_name: str
) -> None:
    response = client.post("/sessions", json={"name": invalid_name})

    assert response.status_code == 422
    assert "detail" in response.json()


def test_get_session_not_found(client: TestClient) -> None:
    response = client.get("/sessions/ZZZZZ")

    assert response.status_code == 404
    assert "detail" in response.json()


def test_delete_session_cascades_sites(
    client: TestClient, db_session: Session
) -> None:
    code = client.post("/sessions", json={"name": "Session test"}).json()["code"]
    site_res = client.post(
        f"/sessions/{code}/sites",
        json={
            "name": "Siège social",
            "address": {
                "street_number": "12",
                "street_name": "rue de Rivoli",
                "post_code": "75001",
                "city": "Paris",
            },
            "coordinates": {"latitude": "48.8566", "longitude": "2.3522"},
        },
    )
    assert site_res.status_code == 201

    delete_res = client.delete(f"/sessions/{code}")
    assert delete_res.status_code == 204

    assert client.get(f"/sessions/{code}").status_code == 404
    remaining_sites = db_session.exec(select(EligibilitySite)).all()
    assert remaining_sites == []


def test_delete_session_not_found(client: TestClient) -> None:
    response = client.delete("/sessions/ZZZZZ")

    assert response.status_code == 404
    assert "detail" in response.json()