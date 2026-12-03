"""Pydantic schemas and domain enumerations for VoiceGuard."""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, field_validator, model_validator


class Severity(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


SEVERITY_ORDER: Dict[Severity, int] = {
    Severity.LOW: 1,
    Severity.MEDIUM: 2,
    Severity.HIGH: 3,
    Severity.CRITICAL: 4,
}


class PolicyCategory(str, Enum):
    FINANCIAL_MISINFORMATION = "financial_misinformation"
    GUARANTEED_RETURNS = "guaranteed_returns"
    FALSE_LOAN_APPROVAL = "false_loan_approval"
    PRIVACY_VIOLATION = "privacy_violation"
    SENSITIVE_CREDENTIAL_REQUEST = "sensitive_credential_request"
    MANDATORY_DISCLOSURE = "mandatory_disclosure"


class JobStatus(str, Enum):
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class DetectionMethod(str, Enum):
    RULE = "rule"
    ML = "ml"
    HYBRID = "hybrid"


class TranscriptTurn(BaseModel):
    speaker: str = Field(..., min_length=1, max_length=32)
    timestamp: datetime
    text: str = Field(..., min_length=1, max_length=20000)

    @field_validator("speaker")
    @classmethod
    def normalize_speaker(cls, v: str) -> str:
        normalized = v.strip().lower()
        if normalized not in {"agent", "customer", "system"}:
            raise ValueError("speaker must be one of: agent, customer, system")
        return normalized

    @field_validator("text")
    @classmethod
    def validate_text_not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("transcript turn text cannot be blank")
        return v


class CallIngestRequest(BaseModel):
    call_id: str = Field(..., min_length=3, max_length=128)
    agent_id: str = Field(..., min_length=2, max_length=128)
    customer_ref: str = Field(..., min_length=2, max_length=128)
    started_at: datetime
    ended_at: datetime
    transcript: List[TranscriptTurn] = Field(..., min_length=1)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    idempotency_key: Optional[str] = Field(default=None, max_length=128)
    audio_uri: Optional[str] = Field(
        default=None,
        description="Optional future audio URI for speech-to-text pipeline integration",
    )

    @field_validator("call_id", "agent_id", "customer_ref")
    @classmethod
    def strip_ids(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Identifier cannot be blank")
        return cleaned

    @model_validator(mode="after")
    def validate_timestamps(self) -> "CallIngestRequest":
        if self.ended_at < self.started_at:
            raise ValueError("ended_at must be greater than or equal to started_at")
        return self


class BatchCallIngestRequest(BaseModel):
    calls: List[CallIngestRequest] = Field(..., min_length=1, max_length=500)


class DetectionRuleSpec(BaseModel):
    keywords: List[str] = Field(default_factory=list)
    regex_patterns: List[str] = Field(default_factory=list)
    required_phrases: List[str] = Field(
        default_factory=list,
        description="For mandatory_disclosure: at least one phrase must appear in agent turns",
    )
    ml_examples: List[str] = Field(
        default_factory=list,
        description="Example violation statements used by the local TF-IDF/ML detector",
    )


class PolicyCreateRequest(BaseModel):
    policy_id: str = Field(..., min_length=3, max_length=64)
    name: str = Field(..., min_length=3, max_length=128)
    description: str = Field(..., min_length=5, max_length=1000)
    severity: Severity
    category: PolicyCategory
    detection_rules: DetectionRuleSpec
    is_active: bool = True


class PolicyUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=3, max_length=128)
    description: Optional[str] = Field(default=None, min_length=5, max_length=1000)
    severity: Optional[Severity] = None
    category: Optional[PolicyCategory] = None
    detection_rules: Optional[DetectionRuleSpec] = None
    is_active: Optional[bool] = None


class ViolationRecord(BaseModel):
    policy_id: str
    policy_name: str
    policy_version: int
    category: PolicyCategory
    severity: Severity
    detection_method: DetectionMethod
    confidence: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Un-calibrated heuristic/ML similarity score (not a calibrated probability)",
    )
    evidence_text: str = Field(..., min_length=1)
    speaker: str
    turn_index: int = Field(..., ge=0)
    explanation: str
    requires_human_review: bool = False


class AuditResultResponse(BaseModel):
    call_id: str
    processing_key: str
    agent_id: str
    customer_ref: str
    status: JobStatus
    overall_severity: Severity
    risk_score: float = Field(..., ge=0.0, le=100.0)
    requires_human_review: bool
    violations: List[ViolationRecord]
    policy_versions_used: Dict[str, int]
    explanation: str
    processing_duration_ms: float
    audited_at: datetime
