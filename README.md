# VoiceGuard — AI Voice Agent Safety & Invariant Verification

**Problem Statement 4 | Yubi Engineering Campus Challenge**

VoiceGuard continuously audits autonomous AI voice-agent conversations against configurable safety policies, combining deterministic rule checks with local TF-IDF semantic similarity detection to catch both explicit and paraphrased compliance violations.

## Architecture

```
[Voice Agent / STT] -> POST /api/v1/calls -> [CallIngestionProcessor (Idempotent)]
                                                       |
                                                       v
[React Dashboard] <--- /api/v1/* <--- [MongoDB: calls, policies, audit_results, processing_jobs, audit_events]
                                                       ^
                                                       |
                                            [AuditService: RuleEngine + MLDetector + RiskScorer]
```

## Technology Stack
- **Backend**: Python 3.12, FastAPI, Pydantic v2
- **Database**: MongoDB (PyMongo)
- **ML/NLP**: Local `scikit-learn` TF-IDF + cosine similarity (no external paid LLM APIs required)
- **Frontend**: React 18, Vite, Tailwind CSS
- **Testing**: Pytest (`mongomock` for isolated reproducible runs)
- **Load Testing**: Locust
- **Deployment**: Docker & Docker Compose

## One-Command Execution

```bash
docker compose up --build
```

- **Backend API & Swagger Docs**: `http://localhost:8000/docs`
- **React Dashboard**: `http://localhost:3000`

## Environment Variables
Copy `.env.example` to `.env` for local development:
- `MONGODB_URI` (default: `mongodb://localhost:27017`)
- `MONGODB_DB_NAME` (default: `voiceguard`)
- `ML_CONFIDENCE_THRESHOLD` (default: `0.55`)

## Running Tests (Pytest)

```bash
pytest -v
```

## Running Load Tests (Locust)

```bash
locust -f tests/performance/locustfile.py --host=http://localhost:8000
```

## Example API Request

```bash
curl -X POST http://localhost:8000/api/v1/calls \
  -H "Content-Type: application/json" \
  -d @data/sample_calls.json
```
