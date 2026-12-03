"""MongoDB index definitions for uniqueness, idempotency, and query performance."""

import logging
from pymongo import ASCENDING, DESCENDING
from pymongo.database import Database

from src.database.collections import (
    AUDIT_EVENTS_COLLECTION,
    AUDIT_RESULTS_COLLECTION,
    CALLS_COLLECTION,
    POLICIES_COLLECTION,
    PROCESSING_JOBS_COLLECTION,
)

logger = logging.getLogger("voiceguard.indexes")


def ensure_indexes(db: Database) -> None:
    """Create all required unique and query indexes idempotently."""
    # calls: unique call_id, query by agent_id and started_at
    db[CALLS_COLLECTION].create_index([("call_id", ASCENDING)], unique=True, name="uniq_call_id")
    db[CALLS_COLLECTION].create_index([("agent_id", ASCENDING), ("started_at", DESCENDING)], name="idx_calls_agent_time")

    # policies: unique (policy_id, version), query by is_active and category
    db[POLICIES_COLLECTION].create_index(
        [("policy_id", ASCENDING), ("version", ASCENDING)],
        unique=True,
        name="uniq_policy_version",
    )
    db[POLICIES_COLLECTION].create_index([("is_active", ASCENDING), ("category", ASCENDING)], name="idx_policy_active_cat")

    # audit_results: unique processing_key prevents duplicate audit records
    db[AUDIT_RESULTS_COLLECTION].create_index([("processing_key", ASCENDING)], unique=True, name="uniq_processing_key")
    db[AUDIT_RESULTS_COLLECTION].create_index([("call_id", ASCENDING)], name="idx_audit_call_id")
    db[AUDIT_RESULTS_COLLECTION].create_index([("agent_id", ASCENDING)], name="idx_audit_agent_id")
    db[AUDIT_RESULTS_COLLECTION].create_index([("overall_severity", ASCENDING)], name="idx_audit_severity")
    db[AUDIT_RESULTS_COLLECTION].create_index([("audited_at", DESCENDING)], name="idx_audit_time")
    db[AUDIT_RESULTS_COLLECTION].create_index([("violations.policy_id", ASCENDING)], name="idx_audit_violation_policy")

    # processing_jobs: unique processing_key, query by status
    db[PROCESSING_JOBS_COLLECTION].create_index([("processing_key", ASCENDING)], unique=True, name="uniq_job_processing_key")
    db[PROCESSING_JOBS_COLLECTION].create_index([("status", ASCENDING), ("updated_at", DESCENDING)], name="idx_job_status")

    # audit_events: traceable event log
    db[AUDIT_EVENTS_COLLECTION].create_index([("call_id", ASCENDING), ("timestamp", DESCENDING)], name="idx_event_call_time")
    db[AUDIT_EVENTS_COLLECTION].create_index([("event_type", ASCENDING)], name="idx_event_type")

    logger.info("MongoDB indexes ensured successfully.")
