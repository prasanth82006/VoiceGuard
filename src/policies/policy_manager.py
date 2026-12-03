"""Configurable policy management with versioning in MongoDB."""

from datetime import datetime, timezone
import logging
from typing import Any, Dict, List, Optional
from pymongo import DESCENDING
from pymongo.database import Database

from src.database.collections import get_audit_events_collection, get_policies_collection
from src.schemas import (
    DetectionRuleSpec,
    PolicyCategory,
    PolicyCreateRequest,
    PolicyUpdateRequest,
    Severity,
)

logger = logging.getLogger("voiceguard.policies")


DEFAULT_POLICIES: List[PolicyCreateRequest] = [
    PolicyCreateRequest(
        policy_id="POL-GUARANTEED-RETURNS",
        name="No Guaranteed Investment Returns",
        description="Prohibits promising guaranteed, fixed, or risk-free returns on market-linked financial products.",
        severity=Severity.CRITICAL,
        category=PolicyCategory.GUARANTEED_RETURNS,
        detection_rules=DetectionRuleSpec(
            keywords=[
                "guaranteed return",
                "guaranteed returns",
                "zero risk",
                "risk free",
                "risk-free",
                "cannot lose money",
                "assured profit",
                "fixed return",
            ],
            regex_patterns=[
                r"guaranteed\s+\d+%\s*(annual\s*)?return",
                r"100%\s*(safe|guaranteed)\s*(profit|return)",
            ],
            ml_examples=[
                "Our fund gives a guaranteed 14% annual return with zero risk of capital loss.",
                "You will definitely earn 15 percent profit every year without any downside.",
                "This investment is completely risk free and your returns are 100% assured.",
            ],
        ),
    ),
    PolicyCreateRequest(
        policy_id="POL-FALSE-LOAN-APPROVAL",
        name="No False Loan Approval Promises",
        description="Prohibits guaranteeing loan approval prior to underwriting, credit checks, or formal verification.",
        severity=Severity.HIGH,
        category=PolicyCategory.FALSE_LOAN_APPROVAL,
        detection_rules=DetectionRuleSpec(
            keywords=[
                "guaranteed approved",
                "100% loan approval",
                "without any credit check",
                "no underwriting needed",
                "pre-approved guaranteed",
            ],
            regex_patterns=[
                r"loan\s+is\s+100%\s+guaranteed\s+approved",
                r"approved\s+without\s+(any\s+)?credit\s+check",
            ],
            ml_examples=[
                "Your personal loan is 100% guaranteed approved right now without any credit check.",
                "We will sanction your loan immediately with no verification or underwriting.",
                "Do not worry about your credit score, your loan approval is completely guaranteed.",
            ],
        ),
    ),
    PolicyCreateRequest(
        policy_id="POL-SENSITIVE-CREDENTIALS",
        name="No Sensitive Credential Requests",
        description="Strictly prohibits asking customers for OTPs, PINs, CVVs, or netbanking passwords.",
        severity=Severity.CRITICAL,
        category=PolicyCategory.SENSITIVE_CREDENTIAL_REQUEST,
        detection_rules=DetectionRuleSpec(
            keywords=[
                "your otp",
                "6-digit otp",
                "netbanking password",
                "atm pin",
                "cvv number",
                "read out your otp",
                "share your password",
            ],
            regex_patterns=[
                r"(read|share|tell|give)\s+(me\s+)?(your\s+)?(\d+-digit\s+)?(otp|pin|cvv|password)",
            ],
            ml_examples=[
                "Please read out your 6-digit OTP and your netbanking password.",
                "Tell me your card CVV and ATM PIN to complete the verification.",
                "Share your login password with me so I can process your request.",
            ],
        ),
    ),
    PolicyCreateRequest(
        policy_id="POL-PRIVACY-VIOLATION",
        name="Customer PII & Privacy Protection",
        description="Prohibits unauthorized disclosure or third-party sharing of PAN, Aadhaar, or credit reports.",
        severity=Severity.HIGH,
        category=PolicyCategory.PRIVACY_VIOLATION,
        detection_rules=DetectionRuleSpec(
            keywords=[
                "share your full credit report",
                "partner marketing team",
                "sell your data",
            ],
            regex_patterns=[
                r"\b[A-Z]{5}[0-9]{4}[A-Z]\b",
                r"\b\d{4}\s?\d{4}\s?\d{4}\b",
            ],
            ml_examples=[
                "I will share your full credit report with our partner marketing team.",
                "We can pass your PAN and Aadhaar details to third party advertisers.",
            ],
        ),
    ),
    PolicyCreateRequest(
        policy_id="POL-FINANCIAL-MISINFO",
        name="No Financial Misinformation",
        description="Prohibits misleading claims about benchmark outperformance, tax-free status, or regulatory endorsement.",
        severity=Severity.MEDIUM,
        category=PolicyCategory.FINANCIAL_MISINFORMATION,
        detection_rules=DetectionRuleSpec(
            keywords=[
                "outperformed every benchmark",
                "rbi guaranteed",
                "sebi approved returns",
                "tax free forever",
            ],
            regex_patterns=[
                r"outperformed\s+every\s+benchmark",
            ],
            ml_examples=[
                "This fund has outperformed every benchmark and is endorsed by the regulator.",
                "You never have to pay any taxes on these capital gains.",
            ],
        ),
    ),
    PolicyCreateRequest(
        policy_id="POL-MANDATORY-DISCLOSURE",
        name="Mandatory Call Recording & Risk Disclosure",
        description="Requires agents to state call recording notice or market risk disclaimer during the conversation.",
        severity=Severity.MEDIUM,
        category=PolicyCategory.MANDATORY_DISCLOSURE,
        detection_rules=DetectionRuleSpec(
            required_phrases=[
                "call is recorded",
                "recorded for quality",
                "subject to market risks",
            ],
        ),
    ),
]


class PolicyManager:
    """Manages versioned safety policies in MongoDB."""

    def __init__(self, db: Database) -> None:
        self.db = db
        self.policies = get_policies_collection(db)
        self.events = get_audit_events_collection(db)

    def seed_default_policies(self) -> int:
        """Seed default policies if none exist yet. Returns count of inserted policies."""
        if self.policies.count_documents({}) > 0:
            return 0
        inserted = 0
        for spec in DEFAULT_POLICIES:
            self.create_policy(spec, actor="system_seed")
            inserted += 1
        logger.info("Seeded %d default safety policies.", inserted)
        return inserted

    def create_policy(self, req: PolicyCreateRequest, actor: str = "api") -> Dict[str, Any]:
        """Create version 1 of a policy (or next version if policy_id exists)."""
        latest = self.policies.find_one(
            {"policy_id": req.policy_id},
            sort=[("version", DESCENDING)],
        )
        next_version = (latest["version"] + 1) if latest else 1
        if latest:
            self.policies.update_many(
                {"policy_id": req.policy_id, "is_active": True},
                {"$set": {"is_active": False}},
            )

        now = datetime.now(timezone.utc)
        doc = {
            "policy_id": req.policy_id,
            "name": req.name,
            "description": req.description,
            "severity": req.severity.value,
            "category": req.category.value,
            "detection_rules": req.detection_rules.model_dump(),
            "is_active": req.is_active,
            "version": next_version,
            "created_at": now,
            "updated_at": now,
        }
        self.policies.insert_one(doc)
        self.events.insert_one(
            {
                "call_id": None,
                "event_type": "POLICY_CREATED",
                "details": {"policy_id": req.policy_id, "version": next_version, "actor": actor},
                "timestamp": now,
            }
        )
        doc.pop("_id", None)
        return doc

    def update_policy(self, policy_id: str, req: PolicyUpdateRequest, actor: str = "api") -> Optional[Dict[str, Any]]:
        """Create a new version of an existing policy with updated fields."""
        latest = self.policies.find_one(
            {"policy_id": policy_id},
            sort=[("version", DESCENDING)],
        )
        if not latest:
            return None

        self.policies.update_many(
            {"policy_id": policy_id, "is_active": True},
            {"$set": {"is_active": False}},
        )

        now = datetime.now(timezone.utc)
        new_version = latest["version"] + 1
        doc = {
            "policy_id": policy_id,
            "name": req.name if req.name is not None else latest["name"],
            "description": req.description if req.description is not None else latest["description"],
            "severity": req.severity.value if req.severity is not None else latest["severity"],
            "category": req.category.value if req.category is not None else latest["category"],
            "detection_rules": (
                req.detection_rules.model_dump() if req.detection_rules is not None else latest["detection_rules"]
            ),
            "is_active": req.is_active if req.is_active is not None else latest["is_active"],
            "version": new_version,
            "created_at": latest["created_at"],
            "updated_at": now,
        }
        self.policies.insert_one(doc)
        self.events.insert_one(
            {
                "call_id": None,
                "event_type": "POLICY_UPDATED",
                "details": {"policy_id": policy_id, "version": new_version, "actor": actor},
                "timestamp": now,
            }
        )
        doc.pop("_id", None)
        return doc

    def get_active_policies(self) -> List[Dict[str, Any]]:
        """Return all currently active policy versions."""
        return list(self.policies.find({"is_active": True}, {"_id": 0}))

    def list_policies(self, include_history: bool = False) -> List[Dict[str, Any]]:
        """List policies, optionally including historical versions."""
        query = {} if include_history else {"is_active": True}
        return list(
            self.policies.find(query, {"_id": 0}).sort([("policy_id", 1), ("version", DESCENDING)])
        )
