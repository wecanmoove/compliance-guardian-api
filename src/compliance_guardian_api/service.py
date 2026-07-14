from __future__ import annotations

from collections.abc import Iterable

from .models import (
    AnalyzeRequest,
    AnalyzeResponse,
    ComplianceGap,
    RiskFinding,
    RiskLevel,
)


RiskRule = tuple[RiskLevel, str, str]


RISK_KEYWORDS: dict[str, RiskRule] = {
    "unlimited liability": (
        RiskLevel.critical,
        "Liability",
        "Uncapped financial exposure for the organization.",
    ),
    "indemnify and hold harmless": (
        RiskLevel.high,
        "Indemnification",
        "Broad indemnification obligation may expose the organization to third-party claims.",
    ),
    "perpetual license": (
        RiskLevel.high,
        "IP / Licensing",
        "Perpetual rights granted without revenue share or termination right.",
    ),
    "automatic renewal": (
        RiskLevel.medium,
        "Contract Term",
        "Contract renews automatically; may be missed by procurement teams.",
    ),
    "exclusive": (
        RiskLevel.medium,
        "Competition",
        "Exclusivity clause may restrict other vendor relationships.",
    ),
    "liquidated damages": (
        RiskLevel.high,
        "Financial",
        "Pre-agreed damages clause may result in significant penalties.",
    ),
    "termination for convenience": (
        RiskLevel.low,
        "Termination",
        "Either party may terminate without cause; advantageous but worth tracking.",
    ),
    "non-compete": (
        RiskLevel.medium,
        "Employment",
        "Non-compete may restrict future hiring or partnerships.",
    ),
    "force majeure": (
        RiskLevel.low,
        "Risk Allocation",
        "Force majeure clause present; verify scope and exclusions.",
    ),
    "governing law": (
        RiskLevel.low,
        "Jurisdiction",
        "Jurisdiction specified; ensure alignment with organizational legal strategy.",
    ),
    "arbitration": (
        RiskLevel.medium,
        "Dispute",
        "Arbitration clause removes court recourse; review carefully.",
    ),
    "confidentiality": (
        RiskLevel.low,
        "Privacy",
        "Confidentiality obligations present; verify duration and scope.",
    ),
    "data processing": (
        RiskLevel.high,
        "Privacy / GDPR",
        "Data processing terms detected; GDPR/CCPA compliance review required.",
    ),
    "personal data": (
        RiskLevel.high,
        "Privacy / GDPR",
        "Personal data handling present; DPA may be required.",
    ),
    "warranty disclaimer": (
        RiskLevel.medium,
        "Warranty",
        "Vendor disclaims implied warranties; verify fitness-for-purpose coverage.",
    ),
    "limitation of liability": (
        RiskLevel.medium,
        "Liability",
        "Liability cap present; ensure it is sufficient relative to contract value.",
    ),
}


POLICY_REQUIREMENTS: dict[str, list[str]] = {
    "GDPR": [
        "data processing",
        "personal data",
        "data subject rights",
        "lawful basis",
        "data retention",
    ],
    "SOC 2": [
        "confidentiality",
        "security",
        "availability",
        "processing integrity",
    ],
    "HIPAA": [
        "protected health information",
        "PHI",
        "covered entity",
        "business associate agreement",
    ],
    "ISO 27001": [
        "information security",
        "risk assessment",
        "access control",
        "incident response",
    ],
}


RISK_RANK = {
    RiskLevel.low: 1,
    RiskLevel.medium: 2,
    RiskLevel.high: 3,
    RiskLevel.critical: 4,
}


class ComplianceService:
    def analyze(self, request: AnalyzeRequest) -> AnalyzeResponse:
        text = request.document_text or request.question or ""
        findings = detect_risks(text)
        gaps = detect_gaps(text, request.policies)
        overall_risk = compute_overall_risk(findings)

        return AnalyzeResponse(
            document_name=request.document_name or "Inline text",
            organization=request.organization,
            overall_risk=overall_risk,
            summary=build_summary(overall_risk, findings, gaps, request),
            findings=findings,
            gaps=gaps,
            recommendations=build_recommendations(findings, gaps),
            action_items=build_action_items(overall_risk, findings),
        )


def detect_risks(text: str) -> list[RiskFinding]:
    lowered = text.lower()
    findings: list[RiskFinding] = []

    for keyword, (level, category, impact) in RISK_KEYWORDS.items():
        if keyword.lower() in lowered:
            findings.append(
                RiskFinding(
                    category=category,
                    level=level,
                    description=f'Clause detected: "{keyword}".',
                    business_impact=impact,
                )
            )

    return findings


def detect_gaps(text: str, policies: Iterable[str]) -> list[ComplianceGap]:
    lowered = text.lower()
    gaps: list[ComplianceGap] = []

    for policy in policies:
        required = _policy_requirements(policy)
        if required is None:
            continue

        for clause in required:
            if clause.lower() not in lowered:
                gaps.append(
                    ComplianceGap(
                        policy=policy,
                        missing_clause=clause,
                        detail=f'Required {policy} element "{clause}" not found in the document.',
                        severity=(
                            RiskLevel.high
                            if policy.lower() in {"gdpr", "hipaa"}
                            else RiskLevel.medium
                        ),
                    )
                )

    return gaps


def compute_overall_risk(findings: Iterable[RiskFinding]) -> RiskLevel:
    levels = [finding.level for finding in findings]
    if RiskLevel.critical in levels:
        return RiskLevel.critical
    if RiskLevel.high in levels:
        return RiskLevel.high
    if RiskLevel.medium in levels:
        return RiskLevel.medium
    return RiskLevel.low


def build_summary(
    risk: RiskLevel,
    findings: list[RiskFinding],
    gaps: list[ComplianceGap],
    request: AnalyzeRequest,
) -> str:
    doc_ref = (
        f'Document "{request.document_name}"'
        if request.document_name is not None
        else "The submitted text"
    )
    categories = {finding.category for finding in findings}
    gap_count = len(gaps)

    gap_text = (
        f"{gap_count} compliance gap(s) detected against the specified policies ({', '.join(request.policies)})."
        if gap_count > 0
        else "No compliance gaps detected against the specified policies."
    )

    return (
        f"{doc_ref} has been analyzed for {request.organization}. "
        f"Overall risk level: {risk.value.upper()}. "
        f"{len(findings)} risk finding(s) identified across {len(categories)} category(ies). "
        f"{gap_text}"
    )


def build_recommendations(
    findings: list[RiskFinding],
    gaps: list[ComplianceGap],
) -> list[str]:
    recommendations: list[str] = []

    if any(finding.level == RiskLevel.critical for finding in findings):
        recommendations.append(
            "Escalate to Legal immediately; critical risk clauses require renegotiation before signature."
        )
    if any(finding.level == RiskLevel.high for finding in findings):
        recommendations.append(
            "Schedule a legal review for all High-risk clauses before approving the contract."
        )
    if any(finding.category == "Privacy / GDPR" for finding in findings):
        recommendations.append(
            "Engage the Data Protection Officer to review GDPR obligations and confirm a DPA is in place."
        )
    if gaps:
        recommendations.append(
            "Address all compliance gaps before finalizing the agreement."
        )
    if any(finding.category == "Contract Term" for finding in findings):
        recommendations.append(
            "Configure calendar reminders for auto-renewal dates at least 90 days in advance."
        )
    if not recommendations:
        recommendations.append(
            "No immediate action required; conduct standard procurement review."
        )

    return recommendations


def build_action_items(
    risk: RiskLevel,
    findings: list[RiskFinding],
) -> list[str]:
    items: list[str] = []

    if RISK_RANK[risk] >= RISK_RANK[RiskLevel.high]:
        items.append("Route for Legal sign-off (SLA: 5 business days).")
    if any(
        finding.category in {"Privacy / GDPR", "Privacy"}
        for finding in findings
    ):
        items.append("Complete GDPR/Privacy impact assessment.")
    if any(finding.category == "Liability" for finding in findings):
        items.append(
            "Validate liability cap against contract value and insurance coverage."
        )
    if any(finding.category == "Financial" for finding in findings):
        items.append(
            "Finance review: assess penalty exposure under liquidated damages clause."
        )
    if risk == RiskLevel.low and not findings:
        items.append("Proceed with standard procurement approval workflow.")

    return items


def _policy_requirements(policy: str) -> list[str] | None:
    for known_policy, requirements in POLICY_REQUIREMENTS.items():
        if known_policy.lower() == policy.lower():
            return requirements
    return None

