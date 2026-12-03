"""Call ingestion processor with idempotency and immutable transcript storage."""

from datetime import datetime, timezone
import logging
from typing import Any, Dict, Tuple
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from src.database.collections import (
    get_audit_events_collection,
    get_calls_collection,
    get_processing_jobs_collection,
)
from src.ingestion.validator import compute_processing_key, validate_call_payload
from src.schemas import CallIngestRequest, JobStatus

logger = logging.getLogger("voiceguard.ingestion")


class CallIngestionProcessor:
    """Validates and persists incoming call transcripts idempotently."""

    def __init__(self, db: Database) -> None:
        self.db = db
        self.calls = get_calls_collection(db)
        self.jobs = get_processing_jobs_collection(db)
        self.events = get_audit_events_collection(db)

    def ingest_call(self, payload: CallIngestRequest) -> Tuple[Dict[str, Any], bool]:
        """Persist a call and create a processing job idempotently.

        Returns:
            (job_doc, is_duplicate)
        """
        is_valid, reason = validate_call_payload(payload)
        if not is_valid:
            raise ValueError(reason)

        processing_key = compute_processing_key(payload)
        now = datetime.now(timezone.utc)

        existing_job = self.jobs.find_one({"processing_key": processing_key}, {"_id": 0})
        if existing_job is not None:
            logger.info("Duplicate ingestion detected for call_id=%s key=%s", payload.call_id, processing_key)
            return existing_job, True

        call_doc = {
            "call_id": payload.call_id,
            "agent_id": payload.agent_id,
            "customer_ref": payload.customer_ref,
            "started_at": payload.started_at,
            "ended_at": payload.ended_at,
            "transcript": [
                {
                    "speaker": t.speaker,
                    "timestamp": t.timestamp,
                    "text": t.text,
                }
                for t in payload.transcript
            ],
            "metadata": payload.metadata,
            "audio_uri": payload.audio_uri,
            "ingested_at": now,
        }

        try:
            self.calls.insert_one(call_doc)
        except DuplicateKeyError:
            # Call already stored; preserve original transcript without overwriting
            logger.info("Call %s already exists in calls collection; preserving original.", payload.call_id)

        job_doc = {
            "processing_key": processing_key,
            "call_id": payload.call_id,
            "agent_id": payload.agent_id,
            "status": JobStatus.PENDING.value,
            "attempts": 0,
            "error": None,
            "created_at": now,
            "updated_at": now,
        }

        try:
            self.jobs.insert_one(job_doc)
            self.events.insert_one(
                {
                    "call_id": payload.call_id,
                    "processing_key": processing_key,
                    "event_type": "CALL_INGESTED",
                    "details": {"agent_id": payload.agent_id, "turn_count": len(payload.transcript)},
                    "timestamp": now,
                }
            )
            job_doc.pop("_id", None)
            return job_doc, False
        except DuplicateKeyError:
            existing = self.jobs.find_one({"processing_key": processing_key}, {"_id": 0})
            return existing or job_doc, True
