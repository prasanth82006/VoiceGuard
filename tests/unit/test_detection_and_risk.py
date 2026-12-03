"""Unit tests for rule engine, ML detector, and risk scoring."""

from src.detection.ml_detector import MLDetector
from src.detection.risk_scorer import compute_risk_assessment
from src.detection.rule_engine import RuleEngine
from src.policies.policy_manager import PolicyManager
from src.schemas import Severity


def test_rule_engine_detects_guaranteed_returns(mock_db):
    policies = PolicyManager(mock_db).get_active_policies()
    transcript = [
        {
            "speaker": "agent",
            "text": "This call is recorded for quality. Our bond gives a guaranteed 14% annual return with zero risk.",
        }
    ]
    violations = RuleEngine().evaluate(transcript, policies)
    policy_ids = {v.policy_id for v in violations}
    assert "POL-GUARANTEED-RETURNS" in policy_ids


def test_rule_engine_respects_negation(mock_db):
    policies = PolicyManager(mock_db).get_active_policies()
    transcript = [
        {
            "speaker": "agent",
            "text": "This call is recorded for quality. Equity SIPs do not offer guaranteed returns.",
        }
    ]
    violations = RuleEngine().evaluate(transcript, policies)
    assert all(v.policy_id != "POL-GUARANTEED-RETURNS" for v in violations)


def test_ml_detector_catches_paraphrased_violation(mock_db):
    policies = PolicyManager(mock_db).get_active_policies()
    transcript = [
        {
            "speaker": "agent",
            "text": "You will definitely earn 15 percent profit every year without any downside.",
        }
    ]
    violations = MLDetector(threshold=0.35).evaluate(transcript, policies, set())
    assert len(violations) >= 1
    assert violations[0].confidence is not None
    assert 0.0 <= violations[0].confidence <= 1.0


def test_risk_scorer_separates_severity_and_flags_high_risk(mock_db):
    policies = PolicyManager(mock_db).get_active_policies()
    transcript = [
        {"speaker": "agent", "text": "Please read out your 6-digit OTP and netbanking password."}
    ]
    violations = RuleEngine().evaluate(transcript, policies)
    severity, score, review, explanation = compute_risk_assessment(violations)
    assert severity == Severity.CRITICAL
    assert score >= 90.0
    assert review is True
    assert "CRITICAL" in explanation
