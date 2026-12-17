from __future__ import annotations

import io

from docx import Document
from fastapi.testclient import TestClient


def _register(client: TestClient, username: str) -> dict[str, str]:
    response = client.post(
        "/api/auth/register",
        json={
            "username": username,
            "password": "StrongPass123",
            "display_name": "测试用户",
        },
    )
    assert response.status_code == 201, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_health_and_auth(client: TestClient) -> None:
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["database_ok"] is True
    assert health.json()["demo_login_enabled"] is True
    assert health.json()["demo_default_credentials"] is True

    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/dashboard").status_code == 401

    stale_asset = client.get("/assets/ReviewListView-obsolete.js")
    assert stale_asset.status_code == 200, stale_asset.text
    assert "ci-chunk-reload-at" in stale_asset.text
    assert "location.replace" in stale_asset.text
    assert stale_asset.headers["cache-control"] == "no-store"

    bad_login = client.post(
        "/api/auth/login", json={"username": "demo", "password": "wrong-password"}
    )
    assert bad_login.status_code == 401

    register = client.post(
        "/api/auth/register",
        json={
            "username": "newuser",
            "password": "StrongPass123",
            "display_name": "新用户",
            "email": "newuser@example.com",
        },
    )
    assert register.status_code == 201
    assert register.json()["user"]["username"] == "newuser"

    duplicate = client.post(
        "/api/auth/register",
        json={
            "username": "newuser",
            "password": "StrongPass123",
            "display_name": "重复用户",
        },
    )
    assert duplicate.status_code == 409


def test_upload_review_and_download_flow(
    client: TestClient,
    auth_headers: dict[str, str],
    sample_contract_bytes: bytes,
) -> None:
    upload = client.post(
        "/api/contracts",
        headers=auth_headers,
        files={
            "file": (
                "技术开发合同.docx",
                sample_contract_bytes,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
        data={"title": "智慧园区技术开发合同"},
    )
    assert upload.status_code == 201, upload.text
    payload = upload.json()
    review_id = payload["review_id"]
    assert payload["contract"]["clause_count"] >= 5

    detail = client.get(f"/api/reviews/{review_id}", headers=auth_headers)
    assert detail.status_code == 200, detail.text
    result = detail.json()
    assert result["status"] == "completed"
    assert result["risk_count"] >= 4
    assert result["risks"]
    assert result["clauses"]
    assert result["report"] is not None
    assert result["engine_mode"]
    for risk in result["risks"]:
        assert risk["severity"] in {"高风险", "中风险", "低风险"}
        assert risk["evidence"]
        assert risk["suggestion"]
    assert any("解除" in risk["title"] for risk in result["risks"])

    download = client.get(f"/api/reviews/{review_id}/report/download", headers=auth_headers)
    assert download.status_code == 200
    assert download.headers["content-type"].startswith(
        "application/vnd.openxmlformats-officedocument"
    )
    assert len(download.content) > 10_000

    reopened = Document(io.BytesIO(download.content))
    all_text = "\n".join(paragraph.text for paragraph in reopened.paragraphs)
    table_text = "\n".join(
        cell.text for table in reopened.tables for row in table.rows for cell in row.cells
    )
    combined = all_text + table_text
    assert "合同审查报告" in combined
    assert "风险明细" in combined
    assert "审查声明" in combined

    review_list = client.get(
        "/api/reviews", headers=auth_headers, params={"risk_level": "高风险"}
    )
    assert review_list.status_code == 200
    assert review_list.json()["total"] >= 1

    contracts = client.get("/api/contracts", headers=auth_headers)
    assert contracts.status_code == 200
    assert contracts.json()["items"][0]["latest_review"]["id"] == review_id

    status = client.get(f"/api/reviews/{review_id}/status", headers=auth_headers)
    assert status.status_code == 200
    assert status.json()["progress"] == 100

    dashboard = client.get("/api/dashboard", headers=auth_headers)
    assert dashboard.status_code == 200
    dashboard_data = dashboard.json()
    assert dashboard_data["stats"]["contracts"] >= 1
    assert dashboard_data["stats"]["reports"] >= 1
    assert len(dashboard_data["trend"]) == 7


def test_contract_review_and_delete_lifecycle(
    client: TestClient, sample_contract_bytes: bytes
) -> None:
    headers = _register(client, "lifecycle_user")
    upload = client.post(
        "/api/contracts",
        headers=headers,
        files={"file": ("lifecycle.docx", sample_contract_bytes)},
    )
    assert upload.status_code == 201, upload.text
    contract_id = upload.json()["contract"]["id"]
    first_review_id = upload.json()["review_id"]

    second = client.post(f"/api/contracts/{contract_id}/reviews", headers=headers)
    assert second.status_code == 201, second.text
    second_review_id = second.json()["review_id"]
    second_detail = client.get(f"/api/reviews/{second_review_id}", headers=headers)
    assert second_detail.status_code == 200
    assert second_detail.json()["status"] == "completed"

    contracts = client.get("/api/contracts", headers=headers).json()["items"]
    item = next(entry for entry in contracts if entry["id"] == contract_id)
    assert item["review_count"] == 2
    assert item["latest_review"]["id"] == second_review_id

    deleted = client.delete(f"/api/contracts/{contract_id}", headers=headers)
    assert deleted.status_code == 204
    assert client.get(f"/api/reviews/{first_review_id}", headers=headers).status_code == 404
    assert client.get(f"/api/contracts/{contract_id}", headers=headers).status_code == 404


def test_review_is_private(client: TestClient, auth_headers: dict[str, str], sample_contract_bytes: bytes) -> None:
    upload = client.post(
        "/api/contracts",
        headers=auth_headers,
        files={"file": ("private.docx", sample_contract_bytes)},
    )
    review_id = upload.json()["review_id"]
    other_headers = _register(client, "otheruser")

    assert client.get(f"/api/reviews/{review_id}", headers=other_headers).status_code == 404
    assert (
        client.get(f"/api/reviews/{review_id}/report/download", headers=other_headers).status_code
        == 404
    )
    assert (
        client.post(
            "/api/contracts",
            headers=auth_headers,
            files={"file": ("bad.txt", b"not a contract")},
        ).status_code
        == 415
    )
    assert (
        client.post(
            "/api/contracts",
            headers=auth_headers,
            files={"file": ("fake.pdf", b"not a pdf")},
        ).status_code
        == 400
    )
    assert (
        client.post(
            "/api/contracts",
            headers=auth_headers,
            files={"file": ("broken.docx", b"PK\x03\x04not-a-zip")},
        ).status_code
        == 400
    )
