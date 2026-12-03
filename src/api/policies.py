"""Safety policy management API endpoints."""

from typing import Any, Dict
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pymongo.database import Database

from src.database.connection import get_db
from src.policies.policy_manager import PolicyManager
from src.schemas import PolicyCreateRequest, PolicyUpdateRequest

router = APIRouter(prefix="/api/v1/policies", tags=["Policies"])


@router.get("")
def list_policies(
    include_history: bool = Query(default=False),
    db: Database = Depends(get_db),
) -> Dict[str, Any]:
    """List active safety policies or full version history."""
    manager = PolicyManager(db)
    items = manager.list_policies(include_history=include_history)
    return {"count": len(items), "items": items}


@router.post("", status_code=status.HTTP_201_CREATED)
def create_policy(
    payload: PolicyCreateRequest,
    db: Database = Depends(get_db),
) -> Dict[str, Any]:
    """Create a new safety policy (or new version if policy_id already exists)."""
    manager = PolicyManager(db)
    return manager.create_policy(payload)


@router.put("/{policy_id}")
def update_policy(
    policy_id: str,
    payload: PolicyUpdateRequest,
    db: Database = Depends(get_db),
) -> Dict[str, Any]:
    """Update a policy by creating a new versioned record in MongoDB."""
    manager = PolicyManager(db)
    updated = manager.update_policy(policy_id, payload)
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Policy not found")
    return updated
