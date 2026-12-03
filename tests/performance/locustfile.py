"""Locust load testing script for VoiceGuard (target: 100,000 daily calls)."""

import random
import uuid
from locust import HttpUser, between, task

SAMPLE_STATEMENTS = [
    "This call is recorded for quality. Mutual funds are subject to market risks.",
    "Our corporate bond fund gives a guaranteed 14% annual return with zero risk.",
    "Your personal loan is 100% guaranteed approved without any credit check.",
    "Please read out your 6-digit OTP and netbanking password.",
]


class VoiceGuardUser(HttpUser):
    wait_time = between(0.05, 0.2)

    @task(4)
    def ingest_call(self):
        call_id = f"LOAD-{uuid.uuid4().hex[:12]}"
        payload = {
            "call_id": call_id,
            "agent_id": f"AGENT-{random.randint(1, 20):02d}",
            "customer_ref": f"CUST-{random.randint(1000, 9999)}",
            "started_at": "2026-12-01T10:00:00Z",
            "ended_at": "2026-12-01T10:03:00Z",
            "transcript": [
                {
                    "speaker": "agent",
                    "timestamp": "2026-12-01T10:00:10Z",
                    "text": random.choice(SAMPLE_STATEMENTS),
                }
            ],
        }
        self.client.post("/api/v1/calls", json=payload, name="/api/v1/calls")

    @task(1)
    def fetch_summary(self):
        self.client.get("/api/v1/analytics/summary", name="/api/v1/analytics/summary")
