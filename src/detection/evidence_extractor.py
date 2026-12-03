"""Evidence extraction helpers for audit transparency."""

from typing import List
from src.schemas import ViolationRecord


def deduplicate_and_enrich_evidence(violations: List[ViolationRecord]) -> List[ViolationRecord]:
    """Ensure every violation has non-empty evidence and deduplicate by (policy_id, turn_index)."""
    seen = set()
    cleaned: List[ViolationRecord] = []
    for v in violations:
        key = (v.policy_id, v.turn_index)
        if key in seen:
            continue
        seen.add(key)
        if not v.evidence_text.strip():
            v.evidence_text = "[No transcript text available]"
        cleaned.append(v)
    return cleaned
