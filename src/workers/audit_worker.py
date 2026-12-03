"""Background/batch audit worker for processing pending or failed jobs."""

import logging
from typing import Dict
from pymongo.database import Database

from src.database.collections import get_processing_jobs_collection
from src.schemas import JobStatus
from src.services.audit_service import AuditService

logger = logging.getLogger("voiceguard.worker")


def process_pending_jobs(db: Database, limit: int = 100) -> Dict[str, int]:
    """Process pending or failed jobs up to `limit`. Returns summary counts."""
    jobs_col = get_processing_jobs_collection(db)
    service = AuditService(db)

    pending = list(
        jobs_col.find(
            {"status": {"$in": [JobStatus.PENDING.value, JobStatus.FAILED.value]}},
            {"processing_key": 1},
        ).limit(limit)
    )

    processed = 0
    failed = 0
    for job in pending:
        try:
            service.run_audit(job["processing_key"])
            processed += 1
        except Exception as exc:
            logger.error("Worker failed on key=%s: %s", job["processing_key"], exc)
            failed += 1

    return {"processed": processed, "failed": failed}
