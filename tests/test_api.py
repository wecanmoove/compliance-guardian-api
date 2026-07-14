from fastapi.testclient import TestClient

from compliance_guardian_api.main import app


client = TestClient(app)


def test_health_returns_healthy_status() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "Healthy"


def test_analyze_detects_risks_and_policy_gaps() -> None:
    response = client.post(
        "/analyze",
        json={
            "documentName": "Vendor-NDA-2026.pdf",
            "documentText": (
                "This agreement includes unlimited liability, automatic renewal, "
                "and data processing of personal data."
            ),
            "organization": "Acme Corp",
            "policies": ["GDPR"],
        },
    )

    body = response.json()

    assert response.status_code == 200
    assert body["documentName"] == "Vendor-NDA-2026.pdf"
    assert body["overallRisk"] == "Critical"
    assert any(
        finding["category"] == "Liability"
        for finding in body["findings"]
    )
    assert any(gap["policy"] == "GDPR" for gap in body["gaps"])
    assert body["recommendations"]
    assert body["actionItems"]


def test_analyze_accepts_question_without_document_text() -> None:
    response = client.post(
        "/analyze",
        json={
            "question": "Does this policy mention confidentiality and SOC 2 availability?",
            "policies": ["SOC 2"],
        },
    )

    assert response.status_code == 200
    assert response.json()["documentName"] == "Inline text"


def test_analyze_requires_document_text_or_question() -> None:
    response = client.post("/analyze", json={"organization": "Acme Corp"})

    assert response.status_code == 400
    assert "Provide at least one" in response.json()["detail"]

