# MoneuxForge

**Automated content production pipeline for the Moneux personal finance app.**

MoneuxForge plans marketing campaigns, generates localized copy via LLMs, enforces compliance and QA gates, renders final image/video assets, schedules posts, publishes to social platforms, and collects analytics to iteratively improve future campaigns.

---

## Architecture

```mermaid
flowchart LR
    A[Plan Campaign] --> B[Draft Content]
    B --> C[QA Gate]
    C --> D[Human Review]
    D --> E[Render Assets]
    E --> F[Final Review]
    F --> G[Schedule & Publish]
    G --> H[Collect Metrics]
    H --> I[Analyze & Learn]
    I -.->|winning patterns| A
```

A strict **state machine** governs every content spec through these stages. Two human review checkpoints ensure quality before rendering and before publishing.

---

## Features

- **Campaign Planning** — Samples region/format distributions, mines content angles, and generates copy via LLM.
- **Compliance Screening** — Scans for money claims, banned phrases, risky patterns, and hook length violations.
- **QA & Localization** — LLM-scored checklist with preflight repair (typo dedup, CTA-slide fixes for carousels).
- **Image Rendering** — Jinja2 HTML templates rendered to PNG via Playwright, with optional AI-generated backgrounds (daily quota-controlled).
- **Video Rendering** — Remotion (React) composition with TTS and FFmpeg caption burn. Also supports direct AI short-video generation with logo overlay.
- **Self-Repair** — Failed video renders are automatically patched via LLM-assisted props repair.
- **Scheduling & Publishing** — APScheduler-driven job loop with pluggable publisher interface (TikTok, YouTube, Instagram skeletons + local mock).
- **Analytics Feedback Loop** — Collects post metrics, performs winner/loser quartile analysis, and persists winning patterns back into future planning.
- **Cost Controls** — Per-stage max price caps in LLM routing and daily image generation quotas.
- **Offline / Fixture Mode** — Deterministic fixture transport when no API key is set, enabling full local development and testing without paid API calls.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Language | Python 3.11+ |
| API | FastAPI |
| Database | SQLModel + SQLAlchemy + SQLite |
| LLM | OpenAI SDK → OpenRouter (multi-model routing) |
| Image Render | Jinja2 + Playwright |
| Video Render | Remotion (TypeScript/React) + FFmpeg |
| TTS | Azure Speech SDK (optional), macOS `say` fallback |
| Scheduling | APScheduler |
| Testing | Pytest |

---

## Project Structure

```
moneuxforge/
├── api/                    # FastAPI routes (campaigns, specs, review, render, ship, analytics)
├── llm/                    # LLM client, per-stage model routing, schemas, fixtures
├── plan/                   # Campaign planner, angle miner, copywriter
├── qa/                     # Gatekeeper, preflight repair, localization QA
├── render/
│   ├── image/              # Template renderer (Playwright), generative renderer
│   └── video/              # Remotion assembler, Grok renderer, TTS, caption burner, repair
│       └── remotion_app/   # TypeScript/React video composition project
├── ship/
│   ├── publishers/         # Local mock, TikTok, YouTube, Instagram (skeletons)
│   ├── analytics/          # Metrics collector, campaign analyst
│   ├── review_queue.py     # Human review checkpoints
│   └── scheduler.py        # APScheduler wiring
├── storage/                # Local filesystem assets, blob storage protocol
├── worker/                 # Scheduled jobs (publish, metrics), periodic loop
├── compliance.py           # Text compliance scanner
├── config.py               # Environment-backed settings
├── db.py                   # Database engine/session lifecycle
├── models.py               # SQLModel entities + Pydantic schemas
└── statemachine.py         # Workflow state transitions

brand/                      # Brand guidelines and assets
scripts/                    # init_db.py, run_pipeline_demo.py
tests/                      # Pytest suite (compliance, statemachine, rendering, e2e)
```

---

## Getting Started

### Prerequisites

- Python 3.11+
- Node.js / npm (for Remotion video rendering)
- FFmpeg on PATH (for caption burn and video processing)
- Playwright browsers (`playwright install`)

### Installation

```bash
# Clone the repo
git clone https://github.com/phanquoctuan20081998/marketing-agent.git
cd marketing-agent

# Install Python dependencies
pip install -r requirements.txt

# Install Playwright browsers
playwright install

# (Optional) Install Remotion dependencies for video rendering
cd moneuxforge/render/video/remotion_app
npm install
cd ../../../..
```

### Configuration

Copy the example environment file and fill in your values:

```bash
cp .env.example .env
```

Key environment variable groups:

| Group | Variables |
|---|---|
| **LLM** | `OPENROUTER_API_KEY`, model IDs, per-stage max prices |
| **TTS** | `AZURE_SPEECH_KEY`, `AZURE_SPEECH_REGION` (optional) |
| **Social APIs** | TikTok, YouTube, Instagram credentials |
| **Storage** | `DB_PATH`, `ASSETS_DIR`, spend/quota controls |

> Without an `OPENROUTER_API_KEY`, the system automatically falls back to fixture mode with deterministic offline responses.

### Initialize the Database

```bash
python scripts/init_db.py
```

### Run the API Server

```bash
uvicorn moneuxforge.api.main:app --reload
```

### Run the Demo Pipeline

```bash
python scripts/run_pipeline_demo.py
```

The demo supports interactive mode, live LLM toggle, render-only reruns, and publish toggle.

---

## API Endpoints

| Method | Path | Description |
|---|---|---|
| POST | `/campaigns` | Plan a new campaign (generates content specs) |
| GET | `/specs` | List / fetch content specs |
| POST | `/review` | Approve or reject at review checkpoints |
| POST | `/render` | Render assets for a spec |
| POST | `/ship` | Schedule or trigger immediate publishing |
| POST | `/analytics` | Run campaign analysis |

---

## Testing

```bash
pytest
```

Test coverage includes compliance rules, LLM fixture/schema validity, state machine transitions, review queue workflows, template rendering, and end-to-end image pipeline.

---

## License

See the repository for license details.
