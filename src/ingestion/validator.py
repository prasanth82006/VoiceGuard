"""Call ingestion validation utilities."""

import hashlib
import json
from typing import Tuple
from src.schemas import CallIngestRequest


def compute_processing_key(call: CallIngestRequest) -> str:
    """Compute a deterministic idempotency key for a call ingestion request.

    If the caller supplies `idempotency_key`, it is combined with `call_id` to
    form a namespaced key. Otherwise, a SHA-256 digest of `call_id` and the
    canonical transcript is used so identical retries map to the same key.
    """
    if call.idempotency_key:
        raw = f"{call.call_id}:{call.idempotency_key.strip()}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]

    transcript_payload = [
        {
            "speaker": t.speaker,
            "timestamp": t.timestamp.isoformat(),
            "text": t.text,
        }
        for t in call.transcript
    ]
    canonical = json.dumps(
        {"call_id": call.call_id, "transcript": transcript_payload},
        sort_keys=True,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:32]


def validate_call_payload(call: CallIngestRequest) -> Tuple[bool, str]:
    """Perform domain-level validation beyond Pydantic schema checks."""
    total_chars = sum(len(turn.text) for turn in call.transcript)
    if total_chars == 0:
        return False, "Transcript contains no text."
    if total_chars > 500_000:
        return False, "Transcript exceeds maximum allowed length (500,000 chars)."
    return True, "OK"
