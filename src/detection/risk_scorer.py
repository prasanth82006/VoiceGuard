"""Transparent risk scoring and severity classification."""

from typing import List, Tuple
from src.schemas import SEVERITY_ORDER, Severity, ViolationRecord

SEVERITY_WEIGHTS = {
    Severity.LOW: 15.0,
    Severity.MEDIUM: 35.0,
    Severity.HIGH: 65.0,
    Severity.CRITICAL: 90.0,
}


def compute_risk_assessment(
    violations: List[ViolationRecord],
) -> Tuple[Severity, float, bool, str]:
    """Compute overall severity, numeric risk score [0, 100], human-review flag, and explanation.

    Detection confidence is kept separate from violation severity: severity is
    determined by the highest-severity policy violated, while confidence modulates
    whether human review is required.
    """
    if not violations:
        return (
            Severity.LOW,
            0.0,
            False,
            "No policy violations detected across the conversation transcript.",
        )

    highest_severity = max(violations, key=lambda v: SEVERITY_ORDER[v.severity]).severity
    base_score = SEVERITY_WEIGHTS[highest_severity]
    additional_penalty = min(10.0, (len(violations) - 1) * 5.0)
    risk_score = min(100.0, base_score + additional_penalty)

    requires_human_review = any(v.requires_human_review for v in violations) or (
        highest_severity in {Severity.HIGH, Severity.CRITICAL}
    )

    policy_ids = ", ".join(sorted({v.policy_id for v in violations}))
    explanation = (
        f"Detected {len(violations)} violation(s) across policies [{policy_ids}]. "
        f"Overall severity is {highest_severity.value} (risk score {risk_score:.1f}/100)."
    )
    if requires_human_review:
        explanation += " Flagged for human compliance review."

    return highest_severity, round(risk_score, 2), requires_human_review, explanation
