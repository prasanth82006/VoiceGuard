"""Concurrency and worker recovery tests."""

from concurrent.futures import ThreadPoolExecutor
from src.database.collections import get_audit_results_collection
from src.workers.audit_worker import process_pending_jobs


def test_concurrent_ingestion_same_call(api_client, mock_db):
    payload = {
        "call_id": "CALL-CONC-001",
        "agent_id": "AGENT-CONC",
        "customer_ref": "CUST-CONC",
        "started_at": "2026-12-01T10:00:00Z",
        "ended_at": "2026-12-01T10:02:00Z",
        "transcript": [
            {
                "speaker": "agent",
                "timestamp": "2026-12-01T10:00:10Z",
                "text": "This call is recorded. Your loan is 100% guaranteed approved.",
            }
        ],
    }

    def send():
        return api_client.post("/api/v1/calls", json=payload).status_code

    with ThreadPoolExecutor(max_workers=5) as pool:
        statuses = list(pool.map(lambda _: send(), range(5)))

    assert all(s == 201 for s in statuses)
    assert get_audit_results_collection(mock_db).count_documents({"call_id": "CALL-CONC-001"}) == 1


def test_async_worker_processes_pending_jobs(api_client, mock_db):
    payload = {
        "call_id": "CALL-ASYNC-001",
        "agent_id": "AGENT-ASYNC",
        "customer_ref": "CUST-ASYNC",
        "started_at": "2026-12-01T10:00:00Z",
        "ended_at": "2026-12-01T10:02:00Z",
        "transcript": [
            {
                "speaker": "agent",
                "timestamp": "2026-12-01T10:00:10Z",
                "text": "This call is recorded. Zero risk guaranteed returns.",
            }
        ],
    }
    res = api_client.post("/api/v1/calls?run_sync=false", json=payload)
    assert res.status_code == 201
    assert res.json()["audit_result"] is None

    summary = process_pending_jobs(mock_db, limit=10)
    assert summary["processed"] == 1
    assert summary["failed"] == 0
