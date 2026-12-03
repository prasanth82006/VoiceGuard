"""MongoDB collection name constants and accessors."""

from pymongo.collection import Collection
from pymongo.database import Database

CALLS_COLLECTION = "calls"
POLICIES_COLLECTION = "policies"
AUDIT_RESULTS_COLLECTION = "audit_results"
PROCESSING_JOBS_COLLECTION = "processing_jobs"
AUDIT_EVENTS_COLLECTION = "audit_events"


def get_calls_collection(db: Database) -> Collection:
    return db[CALLS_COLLECTION]


def get_policies_collection(db: Database) -> Collection:
    return db[POLICIES_COLLECTION]


def get_audit_results_collection(db: Database) -> Collection:
    return db[AUDIT_RESULTS_COLLECTION]


def get_processing_jobs_collection(db: Database) -> Collection:
    return db[PROCESSING_JOBS_COLLECTION]


def get_audit_events_collection(db: Database) -> Collection:
    return db[AUDIT_EVENTS_COLLECTION]
