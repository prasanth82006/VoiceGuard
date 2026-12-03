"""API endpoint tests for ingestion, policies, audits, and analytics."""


def _sample_call(call_id="CALL-API-001"):
    return {
        "call_id": call_id,
        "agent_id": "AGENT-01",
        "customer_ref": "CUST-01",
        "started_at": "2026-12-01T10:00:00Z",
        "ended_at": "2026-12-01T10:05:00Z",
        "transcript": [
            {
                "speaker": "agent",
                "timestamp": "2026-12-01T10:00:10Z",
                "text": "Your personal loan is 100% guaranteed approved without any credit check.",
            }
        ],
    }


def test_ingest_and_search_audit(api_client):
    res = api_client.post("/api/v1/calls", json=_sample_call())
    assert res.status_code == 201
    body = res.json()
    assert body["duplicate"] is False
    assert body["audit_result"]["overall_severity"] in {"HIGH", "CRITICAL"}

    search = api_client.get("/api/v1/audits", params={"call_id": "CALL-API-001"})
    assert search.status_code == 200
    assert search.json()["count"] == 1


def test_reject_malformed_timestamps(api_client):
    bad = _sample_call("CALL-BAD-TIME")
    bad["ended_at"] = "2026-12-01T09:00:00Z"  # before started_at
    res = api_client.post("/api/v1/calls", json=bad)
    assert res.status_code == 422


def test_policy_versioning_via_api(api_client):
    res = api_client.put(
        "/api/v1/policies/POL-FINANCIAL-MISINFO",
        json={"severity": "HIGH"},
    )
    assert res.status_code == 200
    assert res.json()["version"] == 2
    assert res.json()["severity"] == "HIGH"
