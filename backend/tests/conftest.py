from __future__ import annotations

import os
import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

TEST_DIR = Path(__file__).resolve().parent
RUNTIME_DIR = TEST_DIR / ".runtime"

if RUNTIME_DIR.exists():
    shutil.rmtree(RUNTIME_DIR, ignore_errors=True)
(RUNTIME_DIR / "uploads").mkdir(parents=True, exist_ok=True)
(RUNTIME_DIR / "reports").mkdir(parents=True, exist_ok=True)

os.environ["ENV"] = "test"
os.environ["DATABASE_URL"] = f"sqlite:///{(RUNTIME_DIR / 'test.db').as_posix()}"
os.environ["UPLOAD_DIR"] = str(RUNTIME_DIR / "uploads")
os.environ["REPORT_DIR"] = str(RUNTIME_DIR / "reports")
os.environ["SECRET_KEY"] = "test-secret-key-for-contract-guardian-only"
os.environ["LLM_PROVIDER"] = "mock"
os.environ["SEED_DEMO_USER"] = "true"
os.environ["MAX_UPLOAD_MB"] = "5"

from app.main import app  # noqa: E402


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(scope="session")
def auth_headers(client: TestClient) -> dict[str, str]:
    response = client.post(
        "/api/auth/login", json={"username": "demo", "password": "Demo@123456"}
    )
    assert response.status_code == 200, response.text
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="session")
def sample_contract_bytes() -> bytes:
    import io

    from docx import Document

    document = Document()
    for line in [
        "技术开发合同",
        "委托方（甲方）：华星科技有限公司",
        "受托方（乙方）：云帆软件有限公司",
        "第一条 合同标的",
        "甲方委托乙方开发智慧园区管理平台，具体功能以双方沟通结果为准。",
        "第二条 合同价款与付款",
        "本合同总价款为人民币500000元。甲方在项目完成后支付款项，验收标准以甲方满意为准。",
        "第三条 知识产权",
        "本项目形成的全部知识产权无偿归甲方所有，乙方不得再使用。",
        "第四条 违约责任",
        "乙方迟延交付的，每逾期一日按合同总额的5%向甲方支付违约金。甲方逾期付款的，不承担任何责任。",
        "第五条 保密",
        "乙方对甲方的保密信息承担永久保密义务。",
        "第六条 解除",
        "甲方有权随时无条件解除本合同，无需通知乙方。",
        "第七条 其他",
        "本合同未尽事宜由双方另行协商。若发生争议，由甲方所在地人民法院管辖。",
        "甲方（盖章）：                乙方（盖章）：",
    ]:
        document.add_paragraph(line)
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()
