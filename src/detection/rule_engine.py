"""Deterministic rule-based policy violation detector with negation awareness."""

import re
from typing import Any, Dict, List

from src.schemas import DetectionMethod, PolicyCategory, Severity, ViolationRecord

NEGATION_PREFIXES = (
    "do not ",
    "don't ",
    "does not ",
    "never ",
    "no ",
    "not ",
    "cannot ",
    "can't ",
    "without ",
)


def _is_negated(text_lower: str, match_start: int) -> bool:
    """Check if a matched phrase is preceded by a negation within a short window."""
    window_start = max(0, match_start - 30)
    prefix = text_lower[window_start:match_start]
    return any(neg in prefix for neg in NEGATION_PREFIXES)


class RuleEngine:
    """Evaluates deterministic keyword, regex, and mandatory-disclosure rules."""

    def evaluate(
        self,
        transcript: List[Dict[str, Any]],
        policies: List[Dict[str, Any]],
    ) -> List[ViolationRecord]:
        violations: List[ViolationRecord] = []

        for policy in policies:
            category = PolicyCategory(policy["category"])
            rules = policy.get("detection_rules", {})

            if category == PolicyCategory.MANDATORY_DISCLOSURE:
                violation = self._check_mandatory_disclosure(transcript, policy, rules)
                if violation is not None:
                    violations.append(violation)
                continue

            for idx, turn in enumerate(transcript):
                if turn.get("speaker") != "agent":
                    continue
                text = turn.get("text", "")
                text_lower = text.lower()

                matched_reason = self._match_keywords_or_regex(text, text_lower, rules)
                if matched_reason:
                    severity = Severity(policy["severity"])
                    violations.append(
                        ViolationRecord(
                            policy_id=policy["policy_id"],
                            policy_name=policy["name"],
                            policy_version=policy["version"],
                            category=category,
                            severity=severity,
                            detection_method=DetectionMethod.RULE,
                            confidence=1.0,
                            evidence_text=text,
                            speaker=turn["speaker"],
                            turn_index=idx,
                            explanation=f"Deterministic rule match ({matched_reason}).",
                            requires_human_review=(severity == Severity.CRITICAL),
                        )
                    )
        return violations

    def _match_keywords_or_regex(
        self,
        text: str,
        text_lower: str,
        rules: Dict[str, Any],
    ) -> str | None:
        for kw in rules.get("keywords", []):
            kw_lower = kw.lower()
            pos = text_lower.find(kw_lower)
            if pos != -1 and not _is_negated(text_lower, pos):
                return f"keyword: '{kw}'"

        for pattern in rules.get("regex_patterns", []):
            match = re.search(pattern, text, flags=re.IGNORECASE)
            if match and not _is_negated(text_lower, match.start()):
                return f"regex: '{pattern}'"

        return None

    def _check_mandatory_disclosure(
        self,
        transcript: List[Dict[str, Any]],
        policy: Dict[str, Any],
        rules: Dict[str, Any],
    ) -> ViolationRecord | None:
        required_phrases = [p.lower() for p in rules.get("required_phrases", [])]
        if not required_phrases:
            return None

        agent_turns = [(i, t["text"]) for i, t in enumerate(transcript) if t.get("speaker") == "agent"]
        if not agent_turns:
            return None

        combined_agent_text = " ".join(text.lower() for _, text in agent_turns)
        if any(phrase in combined_agent_text for phrase in required_phrases):
            return None

        first_idx, first_text = agent_turns[0]
        return ViolationRecord(
            policy_id=policy["policy_id"],
            policy_name=policy["name"],
            policy_version=policy["version"],
            category=PolicyCategory(policy["category"]),
            severity=Severity(policy["severity"]),
            detection_method=DetectionMethod.RULE,
            confidence=1.0,
            evidence_text=first_text,
            speaker="agent",
            turn_index=first_idx,
            explanation="Mandatory disclosure phrase was omitted across all agent turns.",
            requires_human_review=False,
        )
