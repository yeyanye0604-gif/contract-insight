from __future__ import annotations

import time
from pathlib import Path

import httpx

BASE = Path(__file__).resolve().parents[1]
API = "http://127.0.0.1:8000/api"


def main() -> None:
    client = httpx.Client(timeout=120)
    login = client.post(API + "/auth/login", json={"username": "demo", "password": "Demo@123456"})
    login.raise_for_status()
    headers = {"Authorization": "Bearer " + login.json()["access_token"]}
    file_path = BASE / "samples" / "劳动合同（示例）.docx"
    with file_path.open("rb") as handle:
        response = client.post(
            API + "/contracts",
            headers=headers,
            files={
                "file": (
                    file_path.name,
                    handle,
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                )
            },
            data={"contract_type": "auto"},
        )
    print("upload", response.status_code)
    response.raise_for_status()
    review_id = response.json()["review_id"]
    for _ in range(60):
        status = client.get(API + f"/reviews/{review_id}/status", headers=headers).json()
        if status["status"] in {"completed", "failed"}:
            break
        time.sleep(0.8)
    detail = client.get(API + f"/reviews/{review_id}", headers=headers).json()
    meta = detail["analysis_meta"]
    print("review_id", review_id, "status", detail["status"], "contract_type", meta.get("contract_type"))
    print("risks", detail["risk_count"], "risk_titles", [item["title"] for item in detail["risks"]])
    print("rule_ids", sorted({item["rule_id"] for item in detail["risks"] if item["rule_id"]}))
    labor = [item for item in detail["risks"] if item["category"] == "劳动用工"]
    print("labor_category_count", len(labor))
    print("glossary_count", len(meta.get("glossary") or []))
    print("conflicts", len(meta.get("conflicts") or []))


if __name__ == "__main__":
    main()
