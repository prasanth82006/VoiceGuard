"""Call ingestion API endpoints."""

from typing import Any, Dict
from fastapi import APIRouter, Depends, HTTPException, status
from pymongo.database import Database

from src.database.collections import get_calls_collection
from src.database.connection import get_db
from src.ingestion.processor import CallIngestionProcessor
from src.schemas import BatchCallIngestRequest, CallIngestRequest
from src.services.audit_service import AuditService

router = APIRouter(prefix="/api/v1/calls", tags=["Calls"])


@router.post("", status_code=status.HTTP_201_CREATED)
def ingest_single_call(
    payload: CallIngestRequest,
    run_sync: bool = True,
    db: Database = Depends(get_db),
) -> Dict[str, Any]:
    """Ingest a single call transcript and optionally run the audit synchronously."""
    processor = CallIngestionProcessor(db)
    try:
        job, is_duplicate = processor.ingest_call(payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    audit_result = None
    if run_sync:
        audit_result = AuditService(db).run_audit(job["processing_key"])

    return {
        "call_id": payload.call_id,
        "processing_key": job["processing_key"],
        "duplicate": is_duplicate,
        "job_status": audit_result["status"] if audit_result else job["status"],
        "audit_result": audit_result,
    }


@router.post("/batch", status_code=status.HTTP_201_CREATED)
def ingest_batch_calls(
    payload: BatchCallIngestRequest,
    run_sync: bool = True,
    db: Database = Depends(get_db),
) -> Dict[str, Any]:
    """Ingest a batch of call transcripts idempotently."""
    processor = CallIngestionProcessor(db)
    audit_service = AuditService(db)
    results = []
    duplicates = 0

    for call in payload.calls:
        job, is_duplicate = processor.ingest_call(call)
        if is_duplicate:
            duplicates += 1
        audit_result = audit_service.run_audit(job["processing_key"]) if run_sync else None
        results.append(
            {
                "call_id": call.call_id,
                "processing_key": job["processing_key"],
                "duplicate": is_duplicate,
                "overall_severity": audit_result["overall_severity"] if audit_result else None,
            }
        )

    return {
        "total_received": len(payload.calls),
        "duplicates": duplicates,
        "results": results,
    }


@router.get("/{call_id}")
def get_call_details(call_id: str, db: Database = Depends(get_db)) -> Dict[str, Any]:
    """Retrieve the original preserved call transcript and metadata."""
    call = get_calls_collection(db).find_one({"call_id": call_id}, {"_id": 0})
    if not call:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Call not found")
    return call
