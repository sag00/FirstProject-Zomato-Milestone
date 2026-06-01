# Phase-Wise Implementation Plan

> **AI-Powered Restaurant Recommendation System (Zomato Mile Case)**  
> Derived from [`Docs/context.md`](./context.md) and [`Docs/architecture.md`](./architecture.md).

---

## Table of Contents

1. [Plan Overview](#1-plan-overview)
2. [Phase Summary](#2-phase-summary)
3. [Dependency Graph](#3-dependency-graph)
4. [Phase 0 — Project Foundation](#phase-0--project-foundation)
5. [Phase 1 — Data Ingestion & Preprocessing](#phase-1--data-ingestion--preprocessing)
6. [Phase 2 — Domain Models & Filter Engine](#phase-2--domain-models--filter-engine)
7. [Phase 3 — Infrastructure & Configuration](#phase-3--infrastructure--configuration)
8. [Phase 4 — LLM Integration Layer](#phase-4--llm-integration-layer)
9. [Phase 5 — Application Orchestration](#phase-5--application-orchestration)
10. [Phase 6 — Presentation Layer (UI)](#phase-6--presentation-layer-ui)
11. [Phase 7 — Testing, Hardening & Documentation](#phase-7--testing-hardening--documentation)
12. [Phase 8 — Deployment & Demo Readiness](#phase-8--deployment--demo-readiness)
13. [Success Criteria Checklist](#success-criteria-checklist)
14. [Risks & Mitigations](#risks--mitigations)
15. [Appendix — Task Tracker Template](#appendix--task-tracker-template)

---

## 1. Plan Overview

### 1.1 Goal

Deliver an end-to-end application that:

1. Loads and preprocesses the [Zomato Hugging Face dataset](https://huggingface.co/datasets/ManikaSaini/zomato-restaurant-recommendation)
2. Accepts user preferences (location, budget, cuisine, rating, extras)
3. Filters candidates deterministically, then uses an LLM to rank and explain
4. Displays top recommendations with structured metadata and AI rationale

### 1.2 Implementation strategy

| Strategy | Rationale |
|----------|-----------|
| **Bottom-up by layer** | Build L5 (data) → L3 (domain) → L6 (infra) → L4 (LLM) → L2 (service) → L1 (UI) |
| **Vertical slice early** | After Phase 2, run filter-only CLI; after Phase 5, wire mock LLM before real API |
| **Incremental demo** | Each phase produces a testable artifact |
| **Milestone-first stack** | Python + Parquet + Streamlit + Groq/Ollama (per architecture §12) |

### 1.3 Architectural mapping

| Phase | Architecture layer(s) | Primary components |
|-------|----------------------|-------------------|
| 0 | All (scaffolding) | Repo, config, models skeleton |
| 1 | L5 – Data | `DatasetLoader`, `Preprocessor`, `RestaurantRepository` |
| 2 | L3 – Domain | `UserPreferences`, `FilterEngine` |
| 3 | L6 – Infrastructure | `Config`, `Logger`, `LLMClient` base |
| 4 | L4 – Integration | `PromptBuilder`, `LLMResponseParser` |
| 5 | L2 – Application | `RecommendationService`, `ResponseFormatter` |
| 6 | L1 – Presentation | Streamlit UI |
| 7 | Cross-cutting | Tests, logging, error paths |
| 8 | Deployment | Docker/local runbook, demo script |

---

## 2. Phase Summary

| Phase | Name | Duration (est.) | Depends on | Key deliverable |
|-------|------|-----------------|------------|-----------------|
| **0** | Project Foundation | 0.5–1 day | — | Runnable repo, env template |
| **1** | Data Ingestion & Preprocessing | 1–2 days | 0 | `data/restaurants.parquet` + ingest CLI |
| **2** | Domain Models & Filter Engine | 1–2 days | 1 | Filter CLI returning ranked candidates |
| **3** | Infrastructure & Configuration | 0.5–1 day | 0 | Config, logging, secrets pattern |
| **4** | LLM Integration Layer | 1–2 days | 2, 3 | Prompt + parse + mock/real LLM |
| **5** | Application Orchestration | 1 day | 2, 4 | `get_recommendations()` end-to-end (no UI) |
| **6** | Presentation Layer | 1–2 days | 5 | Streamlit app |
| **7** | Testing & Hardening | 1–2 days | 5, 6 | Test suite, fallbacks verified |
| **8** | Deployment & Demo | 0.5–1 day | 7 | README, demo script, optional Docker |

**Total estimated effort**: ~8–14 days (solo developer, milestone pace)

```mermaid
gantt
    title Implementation Timeline (indicative)
    dateFormat  YYYY-MM-DD
    section Foundation
    Phase 0 Foundation           :p0, 2026-05-24, 1d
    section Data
    Phase 1 Data Pipeline        :p1, after p0, 2d
  section Domain
    Phase 2 Filter Engine          :p2, after p1, 2d
    Phase 3 Infrastructure         :p3, after p0, 1d
    section AI
    Phase 4 LLM Integration        :p4, after p2 p3, 2d
    Phase 5 Orchestration            :p5, after p4, 1d
    section UI
    Phase 6 Streamlit UI           :p6, after p5, 2d
    section Quality
    Phase 7 Testing                :p7, after p6, 2d
    Phase 8 Deploy & Demo          :p8, after p7, 1d
```

---

## 3. Dependency Graph

```mermaid
flowchart TD
    P0[Phase 0<br/>Foundation]
    P1[Phase 1<br/>Data Pipeline]
    P2[Phase 2<br/>Filter Engine]
    P3[Phase 3<br/>Infrastructure]
    P4[Phase 4<br/>LLM Layer]
    P5[Phase 5<br/>Orchestrator]
    P6[Phase 6<br/>UI]
    P7[Phase 7<br/>Testing]
    P8[Phase 8<br/>Deploy]

    P0 --> P1
    P0 --> P3
    P1 --> P2
    P2 --> P4
    P3 --> P4
    P4 --> P5
    P5 --> P6
    P6 --> P7
    P7 --> P8

    P2 -.->|filter-only CLI| CLI2[Early validation]
    P5 -.->|service CLI| CLI5[Pipeline without UI]
```

**Parallelization note**: Phase 3 can run in parallel with Phase 1–2 after Phase 0 completes.

---

## Phase 0 — Project Foundation

### Objective

Establish repository structure, dependencies, shared domain model stubs, and development conventions so later phases plug in cleanly.

### Architecture alignment

- Repository layout (architecture §12)
- Interfaces: `UserPreferences`, `Restaurant` (architecture §9)
- Config keys defined (architecture §11.1)

### Tasks

| # | Task | Owner | Status |
|---|------|-------|--------|
| 0.1 | Initialize Python project (`pyproject.toml` or `requirements.txt`) | Dev | ☐ |
| 0.2 | Create folder structure per architecture | Dev | ☐ |
| 0.3 | Add `.gitignore` (`.env`, `data/`, `__pycache__/`, `.venv/`) | Dev | ☐ |
| 0.4 | Create `.env.example` with `HF_DATASET_ID`, `DATA_PATH`, `LLM_PROVIDER`, `LLM_API_KEY`, `LLM_MODEL`, `MAX_CANDIDATES`, `DEFAULT_TOP_K` | Dev | ☐ |
| 0.5 | Define Pydantic models: `Restaurant`, `UserPreferences`, `RecommendationResult`, `RecommendationResponse` | Dev | ☐ |
| 0.6 | Add `src/config.py` using `pydantic-settings` | Dev | ☐ |
| 0.7 | Add minimal `README.md` with setup steps (expanded in Phase 8) | Dev | ☐ |
| 0.8 | Verify `python -m venv` and `pip install -r requirements.txt` works | Dev | ☐ |

### Suggested structure (create empty `__init__.py` files)

```
zomato-recommendation/
├── src/
│   ├── ingestion/
│   ├── domain/
│   ├── integration/
│   ├── services/
│   └── config.py
├── app/
│   └── streamlit_app.py      # placeholder
├── data/                     # gitignored
├── tests/
├── Docs/
├── .env.example
└── requirements.txt
```

### Dependencies

```
pandas>=2.0
datasets>=2.14
pyarrow>=14.0
pydantic>=2.0
pydantic-settings>=2.0
python-dotenv>=1.0
```

### Acceptance criteria

- [ ] Project installs without errors
- [ ] Pydantic models validate sample JSON for preferences and restaurant
- [ ] Config loads from environment with sensible defaults
- [ ] No secrets committed to git

### Exit artifact

Scaffolded repo ready for data pipeline implementation.

---

## Phase 1 — Data Ingestion & Preprocessing

### Objective

Implement **offline/startup pipeline**: Hugging Face → preprocess → persist to `Restaurant Store`.

### Architecture alignment

- §5.1 Data Ingestion Module
- §5.2 Preprocessor
- §6.2 Storage (Parquet for v1)
- Context workflow §1 (Data Ingestion)

### Tasks

| # | Task | Details |
|---|------|---------|
| 1.1 | **DatasetLoader** | `load_dataset("ManikaSaini/zomato-restaurant-recommendation")` via `datasets` |
| 1.2 | **Column discovery** | Inspect raw schema; document field mapping in code comments |
| 1.3 | **Preprocessor — mapping** | Map to canonical fields: `id`, `name`, `location`, `cuisines`, `rating`, `cost_for_two`, `budget_tier`, `address`, `highlights` |
| 1.4 | **Preprocessor — cleaning** | Drop rows missing `name`, `location`, or `rating`; trim strings |
| 1.5 | **Preprocessor — normalization** | Lowercase cuisines; split multi-cuisine strings; normalize city names |
| 1.6 | **Budget tiers** | Derive `low` / `medium` / `high` from `cost_for_two` percentiles or fixed INR thresholds |
| 1.7 | **Deduplication** | Remove duplicate `(name, location)` |
| 1.8 | **Persistence** | Write `data/restaurants.parquet`; skip re-download if file exists (idempotent ingest) |
| 1.9 | **RestaurantRepository** | `load()`, `get_all()`, `count()`, `health_check()` |
| 1.10 | **CLI: ingest** | `python -m src.ingestion.cli ingest` prints row count and duration |
| 1.11 | **Logging** | INFO on ingestion complete (`row_count`, `duration_ms`) |

### Field mapping checklist

| Canonical field | Source column (discover at runtime) |
|-----------------|--------------------------------------|
| `name` | TBD from dataset |
| `location` | Local neighborhood (e.g. Indiranagar, Bellandur, etc.) |
| `cuisines` | Cuisine string → list |
| `rating` | Aggregate rating |
| `cost_for_two` | Approx cost field |
| `budget_tier` | Computed |

### Acceptance criteria

- [ ] Ingest completes successfully from Hugging Face
- [ ] Parquet file created under `data/`
- [ ] ≥ 90% of rows retain valid `name`, `location`, `rating`, `cuisines`
- [ ] `RestaurantRepository.load()` returns typed `Restaurant` list
- [ ] Re-running ingest skips download when cache valid
- [ ] Unit tests: budget tier logic, cuisine split, rating coercion

### Exit artifact

`data/restaurants.parquet` + working ingest command + repository API.

---

## Phase 2 — Domain Models & Filter Engine

### Objective

Implement deterministic filtering **before** any LLM call—core of “structured-first, LLM-second.”

### Architecture alignment

- §5.3 Filter & Query Engine
- Context workflow §3 (Integration prep) — filter half
- Success criterion: preferences honored

### Tasks

| # | Task | Details |
|---|------|---------|
| 2.1 | **Validate preferences** | Pydantic validators: non-empty location/cuisine, `min_rating` in [0, 5], valid budget enum |
| 2.2 | **Filter: location** | Case-insensitive match on `location` |
| 2.3 | **Filter: cuisine** | Any overlap with `cuisines` list |
| 2.4 | **Filter: min rating** | `rating >= min_rating` |
| 2.5 | **Filter: budget** | `budget_tier == user.budget` |
| 2.6 | **Filter: additional** | Keyword match in `highlights` or name (family-friendly, quick service) |
| 2.7 | **Sort & cap** | Sort by rating desc; cap at `MAX_CANDIDATES` (default 30) |
| 2.8 | **FilterEngine API** | `filter(prefs: UserPreferences) -> list[Restaurant]` |
| 2.9 | **Empty result handling** | Return empty list with metadata (no exception) |
| 2.10 | **CLI: filter** | Accept JSON prefs; print candidate table |
| 2.11 | **Unit tests** | Each filter dimension + combined scenario |

### Filter pipeline (implement in order)

```
validate → location → cuisine → min_rating → budget → additional → sort → cap
```

### Acceptance criteria

- [ ] Indiranagar + Italian + medium + rating ≥ 4.0 returns only matching rows
- [ ] Filter latency < 500ms on full dataset (in-memory)
- [ ] Candidate count never exceeds `MAX_CANDIDATES`
- [ ] CLI demonstrates filter-only recommendations (rating-sorted, no LLM)
- [ ] Unit test coverage for edge cases: no matches, partial additional tags

### Exit artifact

`FilterEngine` + filter CLI — **first vertical slice** without AI.

---

## Phase 3 — Infrastructure & Configuration

### Objective

Harden cross-cutting concerns: configuration, logging, and LLM client abstraction.

### Architecture alignment

- §4 Layer L6
- §11 Cross-Cutting Concerns
- Can run **in parallel** with Phase 1–2

### Tasks

| # | Task | Details |
|---|------|---------|
| 3.1 | **Config module** | Centralize all env vars; validate on startup |
| 3.2 | **Structured logging** | Standard format; log levels per architecture §11.2 |
| 3.3 | **LLMClient interface** | Abstract `complete(messages) -> str` |
| 3.4 | **Groq implementation** | Use official SDK; JSON mode if available |
| 3.5 | **Ollama implementation** (optional) | Local dev without API costs |
| 3.6 | **Retry & timeout** | Exponential backoff; configurable timeout (e.g., 30s) |
| 3.7 | **Secret handling** | Fail fast if `LLM_API_KEY` missing when provider requires it |
| 3.8 | **Sanitization helper** | Truncate/sanitize `additional` free-text (prompt injection guard) |

### Acceptance criteria

- [ ] Config loads and fails clearly on missing required keys
- [ ] Logger emits structured messages for ingest, filter, LLM events
- [ ] LLM client can be swapped via config (`LLM_PROVIDER=groq|ollama`)
- [ ] Timeout triggers catchable exception for orchestrator fallback

### Exit artifact

`Config`, `Logger`, `LLMClient` ready for Phase 4.

---

## Phase 4 — LLM Integration Layer

### Objective

Build prompt construction, LLM invocation, response parsing, and validation—with grounding controls.

### Architecture alignment

- §5.4 Integration Layer (Prompt Builder)
- §5.5 Recommendation Engine
- §7 Integration & LLM Layer (schema, hallucination controls)
- Context workflow §3–4

### Tasks

| # | Task | Details |
|---|------|---------|
| 4.1 | **PromptBuilder — system prompt** | Role, constraints, JSON schema, “do not invent restaurants” |
| 4.2 | **PromptBuilder — user prompt** | Serialize preferences + candidate table (minimal columns) |
| 4.3 | **Token budget** | Limit candidates and field verbosity in prompt |
| 4.4 | **LLMResponseParser** | Parse JSON; validate against Pydantic schema |
| 4.5 | **ID grounding** | Reject `restaurant_id` not in candidate set |
| 4.6 | **Merge logic** | Join LLM ranks/explanations with `Restaurant` entities |
| 4.7 | **Optional summary** | Support `summary` field in response |
| 4.8 | **MockLLMClient** | Return fixed JSON for tests and offline dev |
| 4.9 | **CLI: recommend** | Prefs JSON → filter → LLM → print ranked output |
| 4.10 | **Prompt snapshot tests** | Ensure prompt structure stable across refactors |

### Expected LLM output schema

```json
{
  "summary": "Optional overview.",
  "recommendations": [
    { "restaurant_id": "...", "rank": 1, "explanation": "..." }
  ]
}
```

### Acceptance criteria

- [ ] LLM returns valid JSON for ≥ 90% of test runs (with real or mock client)
- [ ] Invalid IDs stripped or trigger fallback
- [ ] Each result includes `rank` and `explanation`
- [ ] Prompt includes only provided restaurant IDs
- [ ] Mock client enables CI without API key

### Exit artifact

`PromptBuilder`, `LLMResponseParser`, working LLM CLI.

---

## Phase 5 — Application Orchestration

### Objective

Wire all modules into `RecommendationService`—single entry point for the UI and tests.

### Architecture alignment

- §4 Layer L2
- §8.2 Recommendation request sequence
- §8.3 Error handling flow
- §9.4 Service interface

### Tasks

| # | Task | Details |
|---|------|---------|
| 5.1 | **RecommendationService** | `ingest()`, `get_recommendations(prefs)`, `health_check()` |
| 5.2 | **Startup flow** | Load parquet if exists; else run ingest |
| 5.3 | **Orchestration** | validate → filter → prompt → LLM → merge → format |
| 5.4 | **ResponseFormatter** | Build `RecommendationResponse` with metadata |
| 5.5 | **Fallback path** | On LLM failure: rating-sorted top-K, `llmUsed=false`, generic explanation |
| 5.6 | **Empty state** | Zero candidates → helpful message, no LLM call |
| 5.7 | **Metadata** | `candidateCount`, `filtersApplied`, `llmUsed`, `latency_ms` |
| 5.8 | **Integration test** | Mock LLM → full pipeline assertion |

### Orchestration pseudocode

```python
def get_recommendations(prefs):
    candidates = filter_engine.filter(prefs)
    if not candidates:
        return empty_response()
    try:
        prompt = prompt_builder.build(prefs, candidates)
        raw = llm_client.complete(prompt)
        parsed = parser.parse(raw, candidates)
        return formatter.format(parsed, candidates, llm_used=True)
    except LLMError:
        return formatter.fallback(candidates, prefs)
```

### Acceptance criteria

- [ ] Single method returns complete `RecommendationResponse`
- [ ] Fallback works when LLM times out (verified via test)
- [ ] No LLM call when candidate list is empty
- [ ] `health_check()` reports `datasetLoaded` and `rowCount`
- [ ] End-to-end latency target: < 15s with LLM (document actual)

### Exit artifact

`RecommendationService` — **full pipeline without UI**.

---

## Phase 6 — Presentation Layer (UI)

### Objective

Deliver Streamlit UI for preference input and recommendation display.

### Architecture alignment

- §10 Presentation Layer
- Context workflow §2 (User Input) and §5 (Output Display)
- Goal G4: actionable, readable output

### Tasks

| # | Task | Details |
|---|------|---------|
| 6.1 | **Streamlit app shell** | `app/streamlit_app.py` entry point |
| 6.2 | **Preference form** | Location (text/select), budget (select), cuisine, min rating (slider), additional (multiselect/text) |
| 6.3 | **Dynamic options** | Populate location/cuisine dropdowns from dataset (unique values) |
| 6.4 | **Submit handler** | Call `RecommendationService.get_recommendations()` |
| 6.5 | **Loading state** | `st.spinner` during LLM call |
| 6.6 | **Results cards** | Name, cuisine, rating, cost, AI explanation per architecture §10 |
| 6.7 | **Summary section** | Display optional LLM `summary` |
| 6.8 | **Empty / error states** | Broaden filters message; show fallback notice if `llmUsed=false` |
| 6.9 | **Sidebar** | Dataset stats (`rowCount`), health status |
| 6.10 | **Styling** | Clean layout; rank badges (#1, #2, …) |

### UI field mapping

| UI control | `UserPreferences` field |
|------------|-------------------------|
| Location | `location` |
| Budget dropdown | `budget` |
| Cuisine | `cuisine` |
| Rating slider | `min_rating` |
| Extras | `additional` |
| Results count | `top_k` (default 5) |

### Acceptance criteria

- [ ] User can submit preferences and see ≥ 1 recommendation (with valid test data)
- [ ] Each card shows: name, cuisine, rating, estimated cost, explanation
- [ ] Loading indicator visible during LLM request
- [ ] Empty state shown when no restaurants match
- [ ] App runs via `streamlit run app/streamlit_app.py`

### Exit artifact

Working Streamlit demo — **milestone-complete user flow**.

---

## Phase 7 — Testing, Hardening & Documentation

### Objective

Ensure reliability, observability, and maintainability before delivery.

### Architecture alignment

- §11.4 Testing strategy
- §14 Non-functional requirements
- Context success criteria

### Tasks

| # | Task | Details |
|---|------|---------|
| 7.1 | **Unit tests — preprocessor** | Schema mapping, budget tiers, dedup |
| 7.2 | **Unit tests — filter** | Per-dimension and combined filters |
| 7.3 | **Unit tests — parser** | Valid JSON, malformed JSON, unknown IDs |
| 7.4 | **Integration test** | Mock LLM full pipeline |
| 7.5 | **Fallback test** | Force LLM exception → rating-sorted results |
| 7.6 | **Manual test matrix** | 5+ preference combos across cities/cuisines |
| 7.7 | **Logging review** | All events from §11.2 present |
| 7.8 | **README** | Setup, env vars, ingest, run UI, architecture link |
| 7.9 | **Code quality** | `ruff` or `flake8`; type hints on public APIs |
| 7.10 | **Sample `.env.example`** | Document every config key |

### Manual test matrix (minimum)

| # | Location | Budget | Cuisine | Min rating | Expected |
|---|----------|--------|---------|------------|----------|
| 1 | Indiranagar | medium | Italian | 4.0 | Non-empty or clear empty state |
| 2 | Bellandur | low | Chinese | 3.5 | Budget filter respected |
| 3 | Koramangala 5th Block | high | North Indian | 4.5 | High rating filter |
| 4 | Invalid area | medium | Italian | 4.0 | Empty state |
| 5 | Indiranagar | medium | Italian | 4.0 + family-friendly | Additional tag applied |

### Acceptance criteria

- [ ] `pytest` passes locally
- [ ] All context success criteria verified (see §Success Criteria Checklist)
- [ ] README enables new developer to run app in < 15 minutes
- [ ] No API keys in repository

### Exit artifact

Test suite + polished README.

---

## Phase 8 — Deployment & Demo Readiness

### Objective

Package the application for repeatable demo and optional containerized run.

### Architecture alignment

- §13 Deployment Topology
- §13.1 Local / demo (milestone)

### Tasks

| # | Task | Details |
|---|------|---------|
| 8.1 | **Runbook** | Step-by-step demo script for evaluators |
| 8.2 | **Pre-ingest option** | Document shipping `data/restaurants.parquet` vs runtime ingest |
| 8.3 | **Dockerfile** (optional) | Python slim image; mount `data/`; env from file |
| 8.4 | **docker-compose** (optional) | Streamlit port 8501 |
| 8.5 | **Demo script** | `scripts/demo.sh` with sample preference JSON |
| 8.6 | **Performance note** | Record typical filter vs LLM latency |
| 8.7 | **Final review** | Walk through ingest → UI → recommendations |

### Demo script outline

1. Clone repo and create venv  
2. Copy `.env.example` → `.env`; add `LLM_API_KEY`  
3. `pip install -r requirements.txt`  
4. `python -m src.ingestion.cli ingest`  
5. `streamlit run app/streamlit_app.py`  
6. Enter: Indiranagar, medium, Italian, 4.0 → Get Recommendations  

### Acceptance criteria

- [ ] Fresh machine can run demo following README only
- [ ] Demo completes in < 5 minutes (excluding first Hugging Face download)
- [ ] Optional Docker build succeeds and serves UI

### Exit artifact

Production-ready milestone submission.

---

## Success Criteria Checklist

Mapped from [`context.md`](./context.md) — verify before marking project complete.

| Criterion | Phase(s) | Verification |
|-----------|----------|--------------|
| Accepts location, budget, cuisine, rating, extras | 0, 2, 6 | UI form + Pydantic validation |
| Uses real-world Zomato dataset | 1 | Parquet from Hugging Face |
| LLM ranks and explains | 4, 5 | Output includes `rank` + `explanation` |
| Readable output (name, cuisine, rating, cost, explanation) | 5, 6 | Streamlit cards |
| End-to-end: ingest → input → filter → LLM → display | 1–6 | Full demo walkthrough |
| Preferences honored (hard filters) | 2 | Filter unit tests |
| Ranked + explained (not raw rows only) | 4, 5 | LLM JSON merged |
| Graceful LLM failure | 5, 7 | Fallback test passes |

---

## Risks & Mitigations

| Risk | Impact | Mitigation | Phase |
|------|--------|------------|-------|
| Dataset schema differs from docs | High | Inspect columns in 1.2; flexible mapper | 1 |
| Hugging Face download slow/blocked | Medium | Cache parquet; document manual download | 1 |
| LLM hallucinates restaurants | High | ID grounding + system prompt | 4 |
| LLM API cost/latency | Medium | Cap candidates; use mini model; Ollama for dev | 3, 4 |
| Empty filter results | Medium | Clear UI message; suggest broader filters | 2, 6 |
| Invalid ratings in raw data | Medium | Coerce/drop in preprocessor | 1 |
| Prompt injection via “additional” | Low | Sanitize + length limit | 3, 4 |

---

## Appendix — Task Tracker Template

Copy into GitHub Issues, Notion, or spreadsheet.

| Phase | Task ID | Description | Priority | Status | Notes |
|-------|---------|-------------|----------|--------|-------|
| 0 | 0.1 | Initialize Python project | P0 | ☐ | |
| 1 | 1.1 | DatasetLoader | P0 | ☐ | |
| 1 | 1.3 | Preprocessor mapping | P0 | ☐ | |
| 2 | 2.8 | FilterEngine API | P0 | ☐ | |
| 3 | 3.4 | Groq LLMClient | P0 | ☐ | |
| 4 | 4.1 | PromptBuilder | P0 | ☐ | |
| 5 | 5.1 | RecommendationService | P0 | ☐ | |
| 6 | 6.1 | Streamlit app | P0 | ☐ | |
| 7 | 7.4 | Integration test | P1 | ☐ | |
| 8 | 8.1 | Demo runbook | P1 | ☐ | |

---

## Reference Documents

| Document | Purpose |
|----------|---------|
| [`context.md`](./context.md) | Requirements and workflow |
| [`architecture.md`](./architecture.md) | System design and interfaces |
| [`ProblemStatement.txt`](./ProblemStatement.txt) | Original milestone brief |
| [Hugging Face dataset](https://huggingface.co/datasets/ManikaSaini/zomato-restaurant-recommendation) | Data source |

---

*This plan follows the layered build order defined in architecture.md and satisfies all success criteria in context.md.*
