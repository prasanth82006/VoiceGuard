"""Analytics, performance metrics, and system health endpoints."""

from typing import Any, Dict, List
from fastapi import APIRouter, Depends
from pymongo.database import Database

from src.database.collections import (
    get_audit_results_collection,
    get_calls_collection,
    get_policies_collection,
    get_processing_jobs_collection,
)
from src.database.connection import get_db, mongo_manager

router = APIRouter(prefix="/api/v1", tags=["Analytics & Health"])


@router.get("/health")
def health_check() -> Dict[str, Any]:
    """System health check including MongoDB connectivity."""
    db_ok = mongo_manager.ping()
    return {
        "status": "healthy" if db_ok else "degraded",
        "mongodb": "connected" if db_ok else "disconnected",
        "service": "VoiceGuard",
    }


@router.get("/analytics/summary")
def analytics_summary(db: Database = Depends(get_db)) -> Dict[str, Any]:
    """Aggregate KPIs, severity distribution, category breakdown, and daily trends."""
    audits_col = get_audit_results_collection(db)
    calls_col = get_calls_collection(db)
    policies_col = get_policies_collection(db)
    jobs_col = get_processing_jobs_collection(db)

    all_audits: List[Dict[str, Any]] = list(audits_col.find({}, {"_id": 0}))
    total_calls = calls_col.count_documents({})
    total_audits = len(all_audits)

    severity_counts = {"LOW": 0, "MEDIUM": 0, "HIGH": 0, "CRITICAL": 0}
    category_counts: Dict[str, int] = {}
    daily_counts: Dict[str, Dict[str, int]] = {}
    total_violations = 0
    human_review_count = 0
    total_duration_ms = 0.0

    for audit in all_audits:
        sev = audit.get("overall_severity", "LOW")
        severity_counts[sev] = severity_counts.get(sev, 0) + 1
        if audit.get("requires_human_review"):
            human_review_count += 1
        total_duration_ms += float(audit.get("processing_duration_ms", 0.0))

        violations = audit.get("violations", [])
        total_violations += len(violations)
        for v in violations:
            cat = v.get("category", "unknown")
            category_counts[cat] = category_counts.get(cat, 0) + 1

        audited_at = audit.get("audited_at")
        day_key = audited_at.strftime("%Y-%m-%d") if hasattr(audited_at, "strftime") else str(audited_at)[:10]
        if day_key not in daily_counts:
            daily_counts[day_key] = {"date": day_key, "calls": 0, "violations": 0}
        daily_counts[day_key]["calls"] += 1
        daily_counts[day_key]["violations"] += len(violations)

    avg_latency_ms = round(total_duration_ms / total_audits, 2) if total_audits > 0 else 0.0
    daily_trends = sorted(daily_counts.values(), key=lambda x: x["date"])

    return {
        "total_calls": total_calls,
        "total_audits": total_audits,
        "total_violations": total_violations,
        "critical_and_high": severity_counts["CRITICAL"] + severity_counts["HIGH"],
        "human_review_queue": human_review_count,
        "avg_processing_ms": avg_latency_ms,
        "active_policies": policies_col.count_documents({"is_active": True}),
        "pending_jobs": jobs_col.count_documents({"status": "PENDING"}),
        "failed_jobs": jobs_col.count_documents({"status": "FAILED"}),
        "severity_distribution": severity_counts,
        "category_distribution": category_counts,
        "daily_trends": daily_trends,
    }
