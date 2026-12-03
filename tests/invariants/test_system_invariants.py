"""System invariant verification tests."""

from src.database.collections import get_audit_results_collection, get_calls_collection
from src.schemas import Severity


def _payload(call_id="CALL-INV-001", text="This call is recorded. Your loan is 100% guaranteed approved."):
    return {
        "call_id": call_id,
        "agent_id": "AGENT-INV",
        "customer_ref": "CUST-INV",
        "started_at": "2026-12-01T10:00:00Z",
        "ended_at": "2026-12-01T10:03:00Z",
        "transcript": [
            {"speaker": "agent", "timestamp": "2026-12-01T10:00:05Z", "text": text}
        ],
    }


def test_invariant_idempotency_no_duplicate_audits(api_client, mock_db):
    p = _payload("CALL-INV-IDEMP")
    r1 = api_client.post("/api/v1/calls", json=p)
    r2 = api_client.post("/api/v1/calls", json=p)
    assert r1.status_code == 201
    assert r2.status_code == 201
    assert r2.json()["duplicate"] is True
    assert get_audit_results_collection(mock_db).count_documents({"call_id": "CALL-INV-IDEMP"}) == 1


def test_invariant_original_transcript_preserved(api_client, mock_db):
    original_text = "This call is recorded. Please read out your 6-digit OTP."
    p = _payload("CALL-INV-ORIG", text=original_text)
    api_client.post("/api/v1/calls", json=p)
    stored = get_calls_collection(mock_db).find_one({"call_id": "CALL-INV-ORIG"})
    assert stored["transcript"][0]["text"] == original_text


def test_invariant_violations_have_evidence_policy_and_valid_severity(api_client):
    p = _payload("CALL-INV-EVID")
    res = api_client.post("/api/v1/calls", json=p)
    audit = res.json()["audit_result"]
    allowed = {s.value for s in Severity}
    assert audit["overall_severity"] in allowed
    assert len(audit["policy_versions_used"]) > 0
    for v in audit["violations"]:
        assert v["evidence_text"].strip() != ""
        assert v["policy_id"] in audit["policy_versions_used"]
        assert v["severity"] in allowed
