"""Audit results and history API endpoints."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pymongo.database import Database

from src.database.collections import get_audit_events_collection, get_audit_results_collection
from src.database.connection import get_db
from src.services.audit_service import AuditService

router = APIRouter(prefix="/api/v1/audits", tags=["Audits"])


@router.get("")
def list_audits(
    call_id: Optional[str] = Query(default=None),
    agent_id: Optional[str] = Query(default=None),
    severity: Optional[str] = Query(default=None),
    policy_id: Optional[str] = Query(default=None),
    date_from: Optional[datetime] = Query(default=None),
    date_to: Optional[datetime] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    skip: int = Query(default=0, ge=0),
    db: Database = Depends(get_db),
) -> Dict[str, Any]:
    """Search and filter audit results."""
    service = AuditService(db)
    items = service.search_audits(
        call_id=call_id,
        agent_id=agent_id,
        severity=severity,
        policy_id=policy_id,
        date_from=date_from,
        date_to=date_to,
        limit=limit,
        skip=skip,
    )
    return {"count": len(items), "items": items}


@router.get("/{call_id}")
def get_audit_by_call(call_id: str, db: Database = Depends(get_db)) -> Dict[str, Any]:
    """Get the audit result and traceable event history for a specific call."""
    audit = get_audit_results_collection(db).find_one({"call_id": call_id}, {"_id": 0})
    if not audit:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Audit result not found")
    events: List[Dict[str, Any]] = list(
        get_audit_events_collection(db).find({"call_id": call_id}, {"_id": 0}).sort("timestamp", 1)
    )
    return {"audit": audit, "events": events}
