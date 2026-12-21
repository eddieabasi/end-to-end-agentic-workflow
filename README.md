# End-to-End Agentic Workflow

Standalone MVP that takes one campaign brief through four stages:

1. **Inventory discovery** — MCP-style `tools/list` and `tools/call`, structured filters, and local RAG ranking.
2. **Media negotiation** — A2A-style agent cards and offer / counter / accept rounds.
3. **Creative generation** — brand-document retrieval plus a DSPy-style prompt signature and a mockable Gemini client.
4. **Serve-time decisioning** — Trusted Match-style serve or suppress rules, with no model call on the hot path.

The sample campaign is Northstar Outdoors, Trailhead jacket, US hikers, budget $50,000, max CPM 28. The local path needs no GCP credentials.

## Architecture

One FastAPI process keeps stage boundaries as separate modules so a later monolith can absorb them without rewriting the contracts.

```
POST /campaigns
  -> discovery (MCP + RAG)
  -> negotiation (A2A)
  -> creative (RAG + Gemini mock)
  -> decision (Trusted Match)
  -> persisted campaign + stage events
```

- `app/stages/` — each stage reads the previous stage output and the campaign brief.
- `app/protocols/` — MCP, A2A, and Trusted Match message shapes.
- `app/rag/` — deterministic embeddings and brand-document retrieval.
- `app/llm/client.py` — `GEMINI_MODE=mock` by default. Live Vertex calls are not used locally.
- `app/store.py` — in-memory store, or SQLite when `DATABASE_URL=sqlite:///./data/workflow.db`.
- `app/events.py` — local event log. Pub/Sub publish runs only when `PUBSUB_PROJECT` and `PUBSUB_TOPIC` are set and the client library is installed.
- `app/security/` — API key check, prompt fencing, secret loading, audit logs.

Cloud SQL is the production store. This MVP documents the connection string and keeps SQLite/memory so a laptop can run the workflow.

## Local setup

```bash
uv sync --group dev
uv run pytest -q
REQUIRE_AUTH=true API_KEY=local-dev-key GEMINI_MODE=mock \
  uv run uvicorn app.main:app --host 127.0.0.1 --port 8080
```

Copy `.env.example` to `.env` only for local overrides. Do not commit `.env`.

## Sample scenario

```bash
curl -sS http://127.0.0.1:8080/health

curl -sS -X POST http://127.0.0.1:8080/campaigns \
  -H "Content-Type: application/json" \
  -H "X-API-Key: local-dev-key" \
  -H "X-Request-Id: sample-northstar" \
  --data @data/sample_campaign.json
```

`scripts/run_sample.sh` runs the same pair of calls.

Expected sample outcome with the seeded inventory:

- Discovery selects `inv-ctv-trail-us` and also returns `inv-display-outdoor-us`.
- Negotiation accepts CPM `19.8` for `2000000` impressions, spend `39600.0`.
- Creative retrieves `brand-northstar-voice` and writes a headline that starts with `Northstar Outdoors`.
- Decision returns `serve` with reason `ELIGIBLE`.

`GET /campaigns/{id}` returns the same stage bundle. Each response includes the event list for the handoff trace.

A German brief in `tests/fixtures/campaign_de.json` selects `inv-ctv-trail-de` and settles at CPM `17.6`. A CPM cap of `18` settles at the floor instead of `19.8`. A budget of `1900` passes discovery and is rejected in negotiation, which suppresses the serve decision.

## API

| Method | Path | Auth | Purpose |
| --- | --- | --- | --- |
| `GET` | `/health` | no | Liveness and runtime mode |
| `POST` | `/campaigns` | `X-API-Key` | Run the four-stage workflow |
| `GET` | `/campaigns/{id}` | `X-API-Key` | Read the stored campaign |

## Tests

```bash
uv run pytest -q
```

Unit tests cover each stage. Input-sensitivity tests fail if a stage ignores geo, format, max CPM, budget, advertiser, or deal status. `tests/integration/test_storyboard.py` runs the full sample path. Gemini stays mocked. GitHub Actions runs the same pytest command.

## Security

- Campaign routes require `X-API-Key` when `REQUIRE_AUTH=true`.
- The local example key is `local-dev-key`. Replace it before any shared deployment.
- `load_secret` reads the environment first. Secret Manager is used only when `SECRET_MANAGER_PROJECT` and `API_KEY_SECRET_ID` are set.
- Untrusted campaign text is fenced and common injection phrases are filtered before prompt assembly.
- Create and complete actions write audit log lines without secret values.

Least-privilege roles for a later GCP deploy:

| Principal | Role | Why |
| --- | --- | --- |
| Cloud Run runtime | `roles/cloudsql.client` | Cloud SQL connections |
| Cloud Run runtime | `roles/secretmanager.secretAccessor` | Read the API key secret only |
| Cloud Run runtime | `roles/pubsub.publisher` | Publish workflow events |
| Cloud Run runtime | `roles/aiplatform.user` | Vertex AI Gemini, when live mode is enabled |
| Cloud Build | `roles/artifactregistry.writer` | Push the built image |
| Cloud Build | `roles/run.admin` | Deploy only if an operator adds a deploy step |

## GCP deployment notes

These commands are documentation. This repository does not create paid resources.

```bash
gcloud config set project PROJECT_ID

gcloud services enable run.googleapis.com sqladmin.googleapis.com \
  pubsub.googleapis.com secretmanager.googleapis.com cloudbuild.googleapis.com \
  artifactregistry.googleapis.com aiplatform.googleapis.com

gcloud artifacts repositories create agent-workflow \
  --repository-format=docker --location=us-central1

gcloud secrets create workflow-api-key --replication-policy=automatic
printf '%s' 'replace-me' | gcloud secrets versions add workflow-api-key --data-file=-

gcloud pubsub topics create workflow-events

gcloud sql instances create workflow-pg \
  --database-version=POSTGRES_16 --tier=db-f1-micro --region=us-central1

gcloud builds submit --config cloudbuild.yaml

gcloud run deploy end-to-end-agentic-workflow \
  --image us-central1-docker.pkg.dev/PROJECT_ID/agent-workflow/end-to-end-agentic-workflow:TAG \
  --region us-central1 \
  --no-allow-unauthenticated \
  --set-env-vars GEMINI_MODE=mock,REQUIRE_AUTH=true,SECRET_MANAGER_PROJECT=PROJECT_ID,API_KEY_SECRET_ID=workflow-api-key \
  --add-cloudsql-instances PROJECT_ID:us-central1:workflow-pg
```

`cloudbuild.yaml` tests and builds the image. It does not deploy and does not provision Cloud SQL, Pub/Sub, or Secret Manager.

Run the API, decision path, and event publisher as one Cloud Run service for this MVP. Split them later only if serve-time latency needs an isolated revision.

## Later integration

Keep the stage result schemas stable. A larger monolith can call `run_discovery`, `run_negotiation`, `run_creative`, and `run_decision` directly, or replace one stage with the focused service that owns that protocol. Swap `MockGemini` for a Vertex client, and swap the in-memory store for Cloud SQL, without changing `POST /campaigns`.

## Contribution workflow

1. Branch from `main`.
2. Use conventional commits.
3. Open a pull request into `main`.
4. Do not merge until review and CI pass.

## License

Internal MVP. No license file is published with this scaffold.
