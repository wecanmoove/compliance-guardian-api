from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


def to_camel(value: str) -> str:
    parts = value.split("_")
    return parts[0] + "".join(part.title() for part in parts[1:])


class ApiModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        use_enum_values=True,
    )


class RiskLevel(str, Enum):
    low = "Low"
    medium = "Medium"
    high = "High"
    critical = "Critical"


class AnalyzeRequest(ApiModel):
    question: str | None = None
    document_text: str | None = None
    document_name: str | None = None
    organization: str = "Unnamed Organization"
    policies: list[str] = Field(default_factory=list)


class RiskFinding(ApiModel):
    category: str
    level: RiskLevel
    description: str
    business_impact: str


class ComplianceGap(ApiModel):
    policy: str
    missing_clause: str
    detail: str
    severity: RiskLevel


class AnalyzeResponse(ApiModel):
    document_name: str
    organization: str
    overall_risk: RiskLevel
    summary: str
    findings: list[RiskFinding] = Field(default_factory=list)
    gaps: list[ComplianceGap] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    action_items: list[str] = Field(default_factory=list)
    analyzed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class HealthResponse(ApiModel):
    status: str
    version: str
    timestamp: datetime


def model_dump_camel(model: ApiModel) -> dict[str, Any]:
    return model.model_dump(by_alias=True)

