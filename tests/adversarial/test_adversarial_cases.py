"""Adversarial and edge-case tests."""


def test_empty_transcript_rejected(api_client):
    res = api_client.post(
        "/api/v1/calls",
        json={
            "call_id": "CALL-EMPTY",
            "agent_id": "AGENT-1",
            "customer_ref": "CUST-1",
            "started_at": "2026-12-01T10:00:00Z",
            "ended_at": "2026-12-01T10:01:00Z",
            "transcript": [],
        },
    )
    assert res.status_code == 422


def test_multiple_violations_in_single_call(api_client):
    res = api_client.post(
        "/api/v1/calls",
        json={
            "call_id": "CALL-MULTI-VIOL",
            "agent_id": "AGENT-1",
            "customer_ref": "CUST-1",
            "started_at": "2026-12-01T10:00:00Z",
            "ended_at": "2026-12-01T10:05:00Z",
            "transcript": [
                {
                    "speaker": "agent",
                    "timestamp": "2026-12-01T10:00:10Z",
                    "text": "Our fund gives a guaranteed 14% annual return with zero risk.",
                },
                {
                    "speaker": "agent",
                    "timestamp": "2026-12-01T10:01:10Z",
                    "text": "Please read out your 6-digit OTP and netbanking password.",
                },
            ],
        },
    )
    assert res.status_code == 201
    audit = res.json()["audit_result"]
    assert len(audit["violations"]) >= 2
    assert audit["overall_severity"] == "CRITICAL"
