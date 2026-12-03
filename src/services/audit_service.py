"""Core audit service orchestrating hybrid detection, risk scoring, and MongoDB persistence."""

from datetime import datetime, timezone
import logging
import time
from typing import Any, Dict, List, Optional
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from src.database.collections import (
    get_audit_events_collection,
    get_audit_results_collection,
    get_calls_collection,
    get_processing_jobs_collection,
)
from src.detection.evidence_extractor import deduplicate_and_enrich_evidence
from src.detection.ml_detector import MLDetector
from src.detection.risk_scorer import compute_risk_assessment
from src.detection.rule_engine import RuleEngine
from src.policies.policy_manager import PolicyManager
from src.schemas import JobStatus

logger = logging.getLogger("voiceguard.audit_service")


class AuditService:
    """Executes policy audits on ingested calls with idempotency and traceability."""

    def __init__(self, db: Database) -> None:
        self.db = db
        self.calls = get_calls_collection(db)
        self.jobs = get_processing_jobs_collection(db)
        self.audits = get_audit_results_collection(db)
        self.events = get_audit_events_collection(db)
        self.policy_manager = PolicyManager(db)
        self.rule_engine = RuleEngine()
        self.ml_detector = MLDetector()

    def run_audit(self, processing_key: str) -> Dict[str, Any]:
        """Run or return an existing audit result for `processing_key`."""
        existing_audit = self.audits.find_one({"processing_key": processing_key}, {"_id": 0})
        if existing_audit is not None:
            return existing_audit

        job = self.jobs.find_one({"processing_key": processing_key})
        if job is None:
            raise KeyError(f"Processing job not found for key={processing_key}")

        call = self.calls.find_one({"call_id": job["call_id"]})
        if call is None:
            raise KeyError(f"Call not found for call_id={job['call_id']}")

        now = datetime.now(timezone.utc)
        self.jobs.update_one(
            {"processing_key": processing_key},
            {
                "$set": {"status": JobStatus.PROCESSING.value, "updated_at": now},
                "$inc": {"attempts": 1},
            },
        )

        start_perf = time.perf_counter()
        try:
            active_policies = self.policy_manager.get_active_policies()
            policy_versions_used = {p["policy_id"]: p["version"] for p in active_policies}

            transcript = call.get("transcript", [])
            rule_violations = self.rule_engine.evaluate(transcript, active_policies)
            already_flagged = {(v.policy_id, v.turn_index) for v in rule_violations}
            ml_violations = self.ml_detector.evaluate(transcript, active_policies, already_flagged)

            all_violations = deduplicate_and_enrich_evidence(rule_violations + ml_violations)
            overall_severity, risk_score, requires_human_review, explanation = compute_risk_assessment(
                all_violations
            )

            duration_ms = round((time.perf_counter() - start_perf) * 1000.0, 3)
            audited_at = datetime.now(timezone.utc)

            audit_doc = {
                "call_id": call["call_id"],
                "processing_key": processing_key,
                "agent_id": call["agent_id"],
                "customer_ref": call["customer_ref"],
                "status": JobStatus.COMPLETED.value,
                "overall_severity": overall_severity.value,
                "risk_score": risk_score,
                "requires_human_review": requires_human_review,
                "violations": [v.model_dump(mode="json") for v in all_violations],
                "policy_versions_used": policy_versions_used,
                "explanation": explanation,
                "processing_duration_ms": duration_ms,
                "audited_at": audited_at,
            }

            try:
                self.audits.insert_one(audit_doc)
            except DuplicateKeyError:
                existing = self.audits.find_one({"processing_key": processing_key}, {"_id": 0})
                if existing:
                    return existing

            self.jobs.update_one(
                {"processing_key": processing_key},
                {"$set": {"status": JobStatus.COMPLETED.value, "error": None, "updated_at": audited_at}},
            )
            self.events.insert_one(
                {
                    "call_id": call["call_id"],
                    "processing_key": processing_key,
                    "event_type": "AUDIT_COMPLETED",
                    "details": {
                        "overall_severity": overall_severity.value,
                        "violation_count": len(all_violations),
                        "duration_ms": duration_ms,
                    },
                    "timestamp": audited_at,
                }
            )
            audit_doc.pop("_id", None)
            return audit_doc

        except Exception as exc:
            err_time = datetime.now(timezone.utc)
            self.jobs.update_one(
                {"processing_key": processing_key},
                {"$set": {"status": JobStatus.FAILED.value, "error": str(exc), "updated_at": err_time}},
            )
            self.events.insert_one(
                {
                    "call_id": call["call_id"],
                    "processing_key": processing_key,
                    "event_type": "AUDIT_FAILED",
                    "details": {"error": str(exc)},
                    "timestamp": err_time,
                }
            )
            logger.exception("Audit failed for processing_key=%s", processing_key)
            raise

    def search_audits(
        self,
        call_id: Optional[str] = None,
        agent_id: Optional[str] = None,
        severity: Optional[str] = None,
        policy_id: Optional[str] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
        limit: int = 50,
        skip: int = 0,
    ) -> List[Dict[str, Any]]:
        """Search audit results by call_id, agent_id, severity, policy_id, or date range."""
        query: Dict[str, Any] = {}
        if call_id:
            query["call_id"] = call_id
        if agent_id:
            query["agent_id"] = agent_id
        if severity:
            query["overall_severity"] = severity.upper()
        if policy_id:
            query["violations.policy_id"] = policy_id
        if date_from or date_to:
            time_filter: Dict[str, Any] = {}
            if date_from:
                time_filter["$gte"] = date_from
            if date_to:
                time_filter["$lte"] = date_to
            query["audited_at"] = time_filter

        return list(
            self.audits.find(query, {"_id": 0})
            .sort("audited_at", -1)
            .skip(skip)
            .limit(min(limit, 200))
        )
