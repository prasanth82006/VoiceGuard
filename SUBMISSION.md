# Submission Header: Problem 4 – AI Voice Agent Safety & Invariant Verification
- **Candidate Name**: Palla Prasanth Kumar
- **Institution & Roll Identifier**: VIT-AP University | [INSERT COLLEGE ROLL NUMBER]
- **GitHub Repository Link**: [INSERT REPOSITORY URL]
- **Target Commit Hash**: [INSERT FINAL SHA]

## 1. Problem Definition
Autonomous AI voice agents in financial services risk making unauthorized promises (guaranteed returns, false loan approvals), requesting sensitive credentials (OTPs, PINs), leaking PII, or omitting mandatory disclosures. VoiceGuard continuously audits transcripts against configurable safety policies at a target scale of 100,000 daily calls (~1.16 calls/sec average, higher at peak).

## 2. Solution Approach with Use Case
VoiceGuard ingests call transcripts via FastAPI, preserves the original transcript immutably in MongoDB, and runs a hybrid detection pipeline: deterministic rules (keywords, regex, mandatory disclosure checks with negation awareness) paired with a local TF-IDF cosine-similarity detector for paraphrased violations. For example, if an agent says *"Your loan is 100% guaranteed approved without any credit check"*, VoiceGuard flags `POL-FALSE-LOAN-APPROVAL` (`HIGH`), extracts the exact turn as evidence, and routes it to human review.

## 3. User Interface Design
Built with React, Vite, and Tailwind CSS, the dashboard provides six views: Overview (KPIs, category breakdown, daily trends), Call History (searchable by call ID, agent ID, severity, policy ID), Call Details & Transcript Viewer, Violations, Active Policies, Analytics, and System Health.

## 4. System Architecture & Technical Approach
The backend is modularized into `api/`, `ingestion/`, `policies/`, `detection/`, `services/`, `workers/`, and `database/`. MongoDB stores five collections (`calls`, `policies`, `audit_results`, `processing_jobs`, `audit_events`) with unique indexes on `call_id`, `(policy_id, version)`, and `processing_key`.

## 5. Invariants, Concurrency & Edge Conditions
Key invariants verified by Pytest include: no duplicate audit records for the same `processing_key`, immutable original transcripts, every violation backed by non-empty evidence and a valid `Severity`, and traceable `policy_versions_used`. Negation handling prevents false positives on compliant disclaimers (e.g., *"do not offer guaranteed returns"*).

## 6. Empirical Benchmarks & Performance Metrics
A reproducible Locust load test (`tests/performance/locustfile.py`) is included to measure RPS, P50/P95/P99 latency, and error rates against a live Dockerized stack. *(Note: Live benchmark execution was not run in this environment because Docker and Python runtimes are not installed on the local host.)*

## 7. Trade-Off Analysis & Scalability Limits
Using local TF-IDF similarity avoids external LLM API latency and cost, enabling sub-millisecond per-turn scoring, though it is less expressive than fine-tuned transformers on complex multi-turn sarcasm. Synchronous ingestion (`run_sync=true`) simplifies API responses, while `run_sync=false` with `audit_worker.py` supports asynchronous scaling.

## 8. AI Assistance Audit Log
AI coding assistance was used to scaffold boilerplate FastAPI routes, Pydantic schemas, and React components. During review, an initial rule-engine draft flagged compliant disclaimers containing *"guaranteed returns"* (e.g., *"equity SIPs do not offer guaranteed returns"*). This was identified via unit testing and fixed by adding `_is_negated()` window checking in `src/detection/rule_engine.py`.
