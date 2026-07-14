from __future__ import annotations

from datetime import datetime, timezone

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.responses import RedirectResponse

from .models import AnalyzeRequest, AnalyzeResponse, HealthResponse
from .service import ComplianceService

app = FastAPI(
    title="Compliance Guardian API",
    version="1.0.0",
    description=(
        "AI-powered contract and compliance risk analysis. "
        "POST a contract or question to /analyze and receive a structured risk report."
    ),
    docs_url="/swagger",
    redoc_url=None,
    openapi_url="/swagger/v1/swagger.json",
)


def get_service() -> ComplianceService:
    return ComplianceService()


@app.get("/", include_in_schema=False)
def root() -> RedirectResponse:
    return RedirectResponse(url="/swagger")


@app.get("/health", response_model=HealthResponse, summary="Liveness check")
def health() -> HealthResponse:
    return HealthResponse(
        status="Healthy",
        version="1.0.0",
        timestamp=datetime.now(timezone.utc),
    )


@app.post(
    "/analyze",
    response_model=AnalyzeResponse,
    summary="Analyze a contract or compliance question",
)
def analyze(
    request: AnalyzeRequest,
    service: ComplianceService = Depends(get_service),
) -> AnalyzeResponse:
    if not (request.document_text or request.question):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide at least one of: documentText, question.",
        )

    return service.analyze(request)

