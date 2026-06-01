# System Architecture: AI-Powered Restaurant Recommendation System

> **Source**: Derived from [`Docs/context.md`](./context.md) and the Zomato milestone problem statement.

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Architectural Goals & Principles](#2-architectural-goals--principles)
3. [High-Level Architecture](#3-high-level-architecture)
4. [Layered Architecture](#4-layered-architecture)
5. [Component Design](#5-component-design)
6. [Data Architecture](#6-data-architecture)
7. [Integration & LLM Layer](#7-integration--llm-layer)
8. [Request Lifecycle & Sequence Flows](#8-request-lifecycle--sequence-flows)
9. [Interfaces & Contracts](#9-interfaces--contracts)
10. [Presentation Layer](#10-presentation-layer)
11. [Cross-Cutting Concerns](#11-cross-cutting-concerns)
12. [Suggested Technology Stack](#12-suggested-technology-stack)
13. [Deployment Topology](#13-deployment-topology)
14. [Non-Functional Requirements](#14-non-functional-requirements)
15. [Future Extensions](#15-future-extensions)

---

## 1. Executive Summary

The system is a **hybrid recommendation pipeline**: structured filtering over a Zomato restaurant dataset narrows candidates, then an **LLM** ranks, explains, and optionally summarizes choices. Users interact through a **presentation layer** that collects preferences and displays ranked results with AI-generated rationale.

| Concern | Approach |
|---------|----------|
| **Data ground truth** | Hugging Face Zomato dataset (preprocessed locally or at startup) |
| **Personalization** | Rule-based filter + LLM reasoning on a bounded candidate set |
| **User experience** | Form-based preferences → structured cards with explanations |
| **Core value** | Human-like recommendations backed by real restaurant metadata |

---

## 2. Architectural Goals & Principles

### Goals (from project context)

| # | Goal |
|---|------|
| G1 | Accept rich user preferences (location, budget, cuisine, rating, extras) |
| G2 | Operate on a real-world, preprocessed restaurant dataset |
| G3 | Use an LLM for ranking, explanation, and optional summary |
| G4 | Present actionable, readable output to the user |

### Design principles

| Principle | Implication |
|-----------|-------------|
| **Separation of concerns** | Ingestion, filtering, LLM, and UI are distinct modules with clear boundaries |
| **Structured-first, LLM-second** | LLM receives only filtered, schema-valid records—not the full raw dataset |
| **Bounded context for LLM** | Cap candidate count (e.g., top 20–50 after filters) to control cost, latency, and hallucination risk |
| **Deterministic filtering** | Location, budget, cuisine, and minimum rating are enforced before LLM invocation |
| **Explainability** | Every recommendation includes structured fields plus an LLM-generated “why” |
| **Fail gracefully** | If LLM fails, fall back to filter-sorted results with a generic message |

---

## 3. High-Level Architecture

### 3.1 System context diagram

```mermaid
C4Context
    title System Context - Restaurant Recommendation Service

    Person(user, "User", "Seeks restaurant recommendations")
    System(app, "Recommendation App", "Filters data + LLM ranking")
    System_Ext(hf, "Hugging Face", "Zomato dataset host")
    System_Ext(llm, "LLM Provider", "Groq / Anthropic / local model")

    Rel(user, app, "Preferences in, recommendations out")
    Rel(app, hf, "Download / load dataset")
    Rel(app, llm, "Prompt with structured candidates")
```

### 3.2 Container / module view

```mermaid
flowchart TB
    subgraph Client["Client Tier"]
        UI[Presentation Layer<br/>Web / CLI]
    end

    subgraph App["Application Tier"]
        API[API / Orchestrator]
        ING[Data Ingestion Module]
        PRE[Preprocessor]
        FIL[Filter & Query Engine]
        INT[Integration Layer<br/>Prompt Builder]
        REC[Recommendation Engine<br/>LLM Client]
        OUT[Response Formatter]
    end

    subgraph Data["Data Tier"]
        DS[(Restaurant Store<br/>Parquet / SQLite / in-memory)]
        CACHE[(Optional: Filter cache)]
    end

    subgraph External["External Services"]
        HF[Hugging Face Dataset]
        LLM[LLM API]
    end

    UI --> API
    API --> FIL
    API --> OUT
    ING --> HF
    ING --> PRE
    PRE --> DS
    FIL --> DS
    FIL --> INT
    INT --> REC
    REC --> LLM
    REC --> OUT
    OUT --> UI
    FIL -.-> CACHE
```

### 3.3 End-to-end pipeline (logical flow)

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         OFFLINE / STARTUP                                │
│  Hugging Face → Load → Preprocess → Normalize → Persist (Restaurant Store) │
└─────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                         ONLINE / PER REQUEST                             │
│  User Input → Validate → Filter → Build Prompt → LLM → Format → Display  │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 4. Layered Architecture

| Layer | Responsibility | Key modules |
|-------|----------------|-------------|
| **L1 – Presentation** | Collect preferences; render recommendations | Web UI, CLI, or Streamlit |
| **L2 – Application / API** | Orchestrate request; enforce validation; handle errors | `RecommendationService`, REST/GraphQL (optional) |
| **L3 – Domain** | Business rules: budget bands, cuisine matching, rating thresholds | `FilterEngine`, `UserPreferences` model |
| **L4 – Integration** | Serialize candidates; craft LLM prompts; parse LLM JSON | `PromptBuilder`, `LLMResponseParser` |
| **L5 – Data** | Load, clean, store restaurant records | `DatasetLoader`, `Preprocessor`, `RestaurantRepository` |
| **L6 – Infrastructure** | HTTP clients, config, logging, secrets | `LLMClient`, `Config`, `Logger` |

```mermaid
flowchart LR
    L1[L1 Presentation] --> L2[L2 Application]
    L2 --> L3[L3 Domain]
    L3 --> L4[L4 Integration]
    L3 --> L5[L5 Data]
    L4 --> L6[L6 Infrastructure]
    L5 --> L6
```

---

## 5. Component Design

### 5.1 Data Ingestion Module

**Purpose**: Fetch and initialize the restaurant corpus from Hugging Face.

| Aspect | Design |
|--------|--------|
| **Input** | Dataset ID: `ManikaSaini/zomato-restaurant-recommendation` |
| **Output** | Raw records passed to Preprocessor |
| **Trigger** | Application startup, CLI `ingest` command, or scheduled job |
| **Idempotency** | Skip re-download if local artifact exists and version matches |

**Responsibilities**:

- Download dataset via `datasets` library or HTTP
- Handle network retries and partial downloads
- Emit ingestion metrics (row count, duration)

---

### 5.2 Preprocessor

**Purpose**: Transform raw rows into a consistent schema for filtering and LLM consumption.

| Step | Operation |
|------|-----------|
| **Column mapping** | Map source fields → canonical `Restaurant` schema |
| **Cleaning** | Trim strings, fix encoding, drop rows with missing critical fields |
| **Normalization** | Standardize city names, cuisine tags (lowercase, split multi-cuisine) |
| **Cost derivation** | Map numeric cost to `low` / `medium` / `high` buckets if not present |
| **Rating coercion** | Parse rating to float; drop invalid values |
| **Deduplication** | Remove duplicate `(name, location)` tuples |
| **Persistence** | Write to Parquet, SQLite, or in-memory DataFrame |

**Canonical fields** (minimum set from context):

| Field | Type | Notes |
|-------|------|-------|
| `id` | string | Stable identifier |
| `name` | string | Restaurant name |
| `location` | string | City / area |
| `cuisines` | list[string] | One or more cuisines |
| `rating` | float | Aggregate rating |
| `cost_for_two` | int | INR or normalized currency |
| `budget_tier` | enum | `low`, `medium`, `high` |
| `address` | string | Optional |
| `highlights` | list[string] | Optional tags for “family-friendly”, etc. |

---

### 5.3 Filter & Query Engine (Domain Layer)

**Purpose**: Deterministically narrow the restaurant store using user preferences **before** any LLM call.

```mermaid
flowchart TD
    P[UserPreferences] --> V[Validate inputs]
    V --> L[Filter by location]
    L --> C[Filter by cuisine]
    C --> R[Filter by min rating]
    R --> B[Filter by budget tier]
    B --> X[Filter by additional tags]
    X --> S[Sort by rating / relevance]
    S --> CAP[Cap to N candidates e.g. 30]
    CAP --> CAND[Candidate list]
```

**Filter rules** (illustrative):

| Preference | Rule |
|------------|------|
| Location | Case-insensitive match on `location` (or fuzzy match for typos) |
| Cuisine | Any overlap with `cuisines` list |
| Min rating | `rating >= min_rating` |
| Budget | `budget_tier` equals user selection |
| Additional | Keyword match in `highlights` or LLM-only soft signal if unstructured |

**Output**: Ordered list of `Restaurant` records (max **N** items, configurable).

---

### 5.4 Integration Layer (Prompt Builder)

**Purpose**: Bridge structured data and the LLM—no business logic beyond formatting and guardrails.

**Responsibilities**:

1. Accept `UserPreferences` + `List[Restaurant]` (candidates)
2. Build a **system prompt** (role, constraints, output JSON schema)
3. Build a **user prompt** (preferences + serialized restaurant table)
4. Enforce token budget (truncate descriptions, limit N)
5. Request structured output (JSON) for reliable parsing

**Prompt design goals** (from context):

- Help the LLM **reason** about fit (not invent restaurants)
- **Rank** only from provided IDs
- **Explain** each pick in 1–2 sentences
- **Optionally** produce a short summary paragraph

---

### 5.5 Recommendation Engine (LLM Client)

**Purpose**: Invoke the LLM and return ranked recommendations with explanations.

| Aspect | Design |
|--------|--------|
| **Input** | Composed prompt + candidate metadata |
| **Output** | `RecommendationResult[]` + optional `summary` |
| **Constraints** | Model must only reference restaurant IDs from input |
| **Parsing** | JSON mode or regex extraction with schema validation |
| **Fallback** | On timeout/parse error → return filter-sorted top-K without AI text |

**LLM tasks** (per context):

| Task | Required |
|------|----------|
| Rank restaurants | Yes |
| Per-restaurant explanation | Yes |
| Overall summary | Optional |

---

### 5.6 Response Formatter & Presentation Layer

**Purpose**: Map domain objects to UI-ready DTOs.

**Per recommendation card**:

| Field | Source |
|-------|--------|
| Restaurant name | `Restaurant.name` |
| Cuisine | Joined `Restaurant.cuisines` |
| Rating | `Restaurant.rating` |
| Estimated cost | `Restaurant.cost_for_two` or tier label |
| AI explanation | `RecommendationResult.explanation` |

---

## 6. Data Architecture

### 6.1 Data flow diagram

```mermaid
flowchart LR
    HF[(Hugging Face<br/>Raw Dataset)]
    RAW[Raw Records]
    CLEAN[Cleaned Restaurant<br/>Entities]
    STORE[(Restaurant Store)]
    CAND[Candidate Subset]
    PROMPT[LLM Prompt Payload]
    RESP[LLM JSON Response]
    VIEW[UI View Models]

    HF --> RAW --> CLEAN --> STORE
    STORE --> CAND --> PROMPT --> RESP --> VIEW
```

### 6.2 Storage options

| Option | Pros | Cons | Best for |
|--------|------|------|----------|
| **In-memory DataFrame** | Simple, fast filters | Reload on restart | Prototypes, Streamlit |
| **Parquet file** | Portable, columnar | No ad-hoc SQL | Medium datasets |
| **SQLite** | Queryable, single file | Manual schema migrations | Production-lite |
| **Vector DB** | Semantic search later | Overkill for v1 | Future enhancement |

**Recommendation for v1**: Parquet or SQLite after preprocessing; load at startup.

### 6.3 Entity relationship (conceptual)

```mermaid
erDiagram
    USER_PREFERENCES ||--o{ RECOMMENDATION_REQUEST : creates
    RECOMMENDATION_REQUEST ||--o{ RESTAURANT_CANDIDATE : includes
    RESTAURANT_CANDIDATE }o--|| RESTAURANT : references
    RECOMMENDATION_REQUEST ||--o{ RECOMMENDATION_RESULT : produces
    RECOMMENDATION_RESULT }o--|| RESTAURANT : describes
```

---

## 7. Integration & LLM Layer

### 7.1 Prompt template structure

```
┌──────────────────────────────────────────┐
│ SYSTEM                                    │
│ - Role: restaurant recommendation expert  │
│ - Only use provided restaurant list       │
│ - Output valid JSON matching schema       │
└──────────────────────────────────────────┘
┌──────────────────────────────────────────┐
│ USER                                      │
│ - Preferences: {location, budget, ...}    │
│ - Candidates: [ {id, name, ...}, ... ]    │
│ - Tasks: rank, explain, summarize         │
└──────────────────────────────────────────┘
```

### 7.2 Expected LLM response schema

```json
{
  "summary": "Optional one-paragraph overview of choices.",
  "recommendations": [
    {
      "restaurant_id": "string",
      "rank": 1,
      "explanation": "Why this fits the user's preferences."
    }
  ]
}
```

### 7.3 Hallucination & safety controls

| Control | Mechanism |
|---------|-----------|
| **Grounding** | Pass explicit `restaurant_id`; reject IDs not in candidate set |
| **Validation** | Post-parse schema check; merge explanations with DB fields |
| **No fabrication** | System prompt: “Do not invent restaurants not in the list” |
| **Token limits** | Cap candidates; omit long free-text fields from prompt |

### 7.4 Cost & latency strategy

| Strategy | Description |
|----------|-------------|
| **Pre-filter aggressively** | Reduce LLM input from thousands to tens of rows |
| **Cache dataset** | Avoid repeated Hugging Face downloads |
| **Optional cache** | Hash `(preferences)` → cached LLM response for demo |
| **Async UI** | Show loading state during LLM call (2–10s typical) |

---

## 8. Request Lifecycle & Sequence Flows

### 8.1 Startup sequence (data ingestion)

```mermaid
sequenceDiagram
    participant App
    participant Loader as Data Ingestion
    participant HF as Hugging Face
    participant Pre as Preprocessor
    participant DB as Restaurant Store

    App->>Loader: initialize()
    Loader->>HF: load_dataset()
    HF-->>Loader: raw rows
    Loader->>Pre: preprocess(raw)
    Pre-->>Loader: Restaurant[]
    Loader->>DB: persist()
    App-->>App: ready for requests
```

### 8.2 Recommendation request sequence

```mermaid
sequenceDiagram
    participant User
    participant UI as Presentation Layer
    participant Svc as Recommendation Service
    participant Fil as Filter Engine
    participant DB as Restaurant Store
    participant PB as Prompt Builder
    participant LLM as LLM Provider
    participant Fmt as Response Formatter

    User->>UI: submit preferences
    UI->>Svc: get_recommendations(prefs)
    Svc->>Fil: filter(prefs)
    Fil->>DB: query
    DB-->>Fil: matching restaurants
    Fil-->>Svc: candidates (≤N)
    alt no candidates
        Svc-->>UI: empty state message
    else has candidates
        Svc->>PB: build_prompt(prefs, candidates)
        PB-->>Svc: messages
        Svc->>LLM: complete(messages)
        LLM-->>Svc: JSON rankings + explanations
        Svc->>Fmt: merge(LLM, candidates)
        Fmt-->>UI: RecommendationCards
        UI-->>User: display results
    end
```

### 8.3 Error handling flow

```mermaid
flowchart TD
    A[Request] --> B{Valid preferences?}
    B -->|No| E1[400 Validation error]
    B -->|Yes| C{Candidates found?}
    C -->|No| E2[Empty state: broaden filters]
    C -->|Yes| D[Call LLM]
    D --> F{LLM success?}
    F -->|Yes| G[Parse & validate JSON]
    F -->|No| H[Fallback: rating-sorted list]
    G --> I{IDs valid?}
    I -->|Yes| J[Return enriched results]
    I -->|No| H
```

---

## 9. Interfaces & Contracts

### 9.1 `UserPreferences`

```typescript
// Conceptual contract (language-agnostic)

interface UserPreferences {
  location: string;           // e.g. "Indiranagar", "Bellandur"
  budget: "low" | "medium" | "high";
  cuisine: string;            // e.g. "Italian"
  minRating: number;          // e.g. 4.0
  additional?: string[];    // e.g. ["family-friendly", "quick service"]
  topK?: number;              // default 5
}
```

### 9.2 `Restaurant`

```typescript
interface Restaurant {
  id: string;
  name: string;
  location: string;
  cuisines: string[];
  rating: number;
  costForTwo: number;
  budgetTier: "low" | "medium" | "high";
  highlights?: string[];
}
```

### 9.3 `RecommendationResult` (API response item)

```typescript
interface RecommendationResult {
  rank: number;
  restaurant: Restaurant;
  explanation: string;        // LLM-generated
}

interface RecommendationResponse {
  summary?: string;           // LLM-generated, optional
  recommendations: RecommendationResult[];
  metadata: {
    candidateCount: number;
    filtersApplied: string[];
    llmUsed: boolean;
  };
}
```

### 9.4 Service interface

```typescript
interface RecommendationService {
  ingest(): Promise<void>;
  getRecommendations(prefs: UserPreferences): Promise<RecommendationResponse>;
  healthCheck(): Promise<{ datasetLoaded: boolean; rowCount: number }>;
}
```

---

## 10. Presentation Layer

### 10.1 UI modules

| Module | Function |
|--------|----------|
| **Preference form** | Inputs for location, budget, cuisine, min rating, additional tags |
| **Submit / loading** | Trigger recommendation; show spinner during LLM |
| **Results list** | Cards sorted by `rank` |
| **Empty / error states** | Actionable copy when no matches or LLM fails |
| **Optional summary** | Collapsible LLM overview above results |

### 10.2 Wireframe (logical layout)

```
┌─────────────────────────────────────────────────────────┐
│  🍽 Restaurant Recommendations (Zomato-style)            │
├─────────────────────────────────────────────────────────┤
│  Location [________]  Budget [low ▼]  Cuisine [______]  │
│  Min Rating [4.0]     Extras [family-friendly, ...]       │
│                              [ Get Recommendations ]    │
├─────────────────────────────────────────────────────────┤
│  Summary (optional): "Based on your love of Italian..." │
├─────────────────────────────────────────────────────────┤
│  #1  Restaurant Name          ★ 4.5   ₹₹               │
│      Italian · Indiranagar · Est. ₹800 for two          │
│      "Great fit because..."  ← AI explanation           │
├─────────────────────────────────────────────────────────┤
│  #2  ...                                                │
└─────────────────────────────────────────────────────────┘
```

### 10.3 UI implementation options

| Option | Fit |
|--------|-----|
| **Streamlit** | Fastest path for milestone demo |
| **React + FastAPI** | Separated frontend/backend |
| **CLI** | Scripting and automated tests |

---

## 11. Cross-Cutting Concerns

### 11.1 Configuration

| Key | Description |
|-----|-------------|
| `HF_DATASET_ID` | Hugging Face dataset path |
| `DATA_PATH` | Local cache for processed data |
| `LLM_PROVIDER` | LLM provider to use (`groq`, `ollama`, `mock`), defaults to `groq` |
| `LLM_API_KEY` | Secret API key (required for `groq`) |
| `LLM_MODEL` | Model identifier (defaults to `llama-3.1-8b-instant` for Groq) |
| `MAX_CANDIDATES` | Upper bound sent to LLM |
| `DEFAULT_TOP_K` | Results shown to user |

### 11.2 Logging & observability

| Event | Level | Fields |
|-------|-------|--------|
| Ingestion complete | INFO | `row_count`, `duration_ms` |
| Filter applied | DEBUG | `prefs`, `candidate_count` |
| LLM request | INFO | `model`, `token_estimate` |
| LLM failure | ERROR | `error`, `fallback_used` |
| Response served | INFO | `top_k`, `latency_ms` |

### 11.3 Security

| Area | Practice |
|------|----------|
| **API keys** | Environment variables only; `.env` in `.gitignore` |
| **Prompt injection** | Sanitize free-text “additional” fields; length limits |
| **PII** | Dataset is public; no user accounts in v1 |

### 11.4 Testing strategy

| Layer | Test type |
|-------|-----------|
| Preprocessor | Unit: schema mapping, budget tiers |
| Filter engine | Unit: each filter dimension + combinations |
| Prompt builder | Snapshot: prompt structure stable |
| LLM parser | Unit: valid/invalid JSON, unknown IDs |
| End-to-end | Integration: mock LLM → full pipeline |

---

## 12. Suggested Technology Stack

| Layer | Options (pick one stack) |
|-------|--------------------------|
| **Language** | Python 3.10+ |
| **Data** | `pandas`, `datasets` (Hugging Face), `pyarrow` |
| **API** | FastAPI or Flask |
| **UI** | Streamlit (recommended for milestone) or React |
| **LLM** | Groq (Llama 3), Anthropic Claude, or Ollama (local) |
| **Config** | `pydantic-settings`, `python-dotenv` |
| **Validation** | `pydantic` v2 |

### Suggested repository layout

```
zomato-recommendation/
├── src/
│   ├── ingestion/          # loader, preprocessor
│   ├── domain/             # models, filter engine
│   ├── integration/        # prompt builder, llm client
│   ├── services/           # recommendation orchestrator
│   └── api/                # FastAPI routes (optional)
├── app/                    # Streamlit entry (optional)
├── data/                   # cached parquet (gitignored)
├── tests/
├── Docs/
│   ├── context.md
│   └── architecture.md
├── .env.example
└── requirements.txt
```

---

## 13. Deployment Topology

### 13.1 Local / demo (milestone)

```mermaid
flowchart TB
    subgraph Laptop["Developer Machine"]
        ST[Streamlit / CLI]
        APP[Python App]
        DATA[(data/restaurants.parquet)]
    end
    HF[Hugging Face]
    LLM[LLM API]

    ST --> APP
    APP --> DATA
    APP --> HF
    APP --> LLM
```

### 13.2 Production-lite (optional)

```mermaid
flowchart LR
    USER[Browser] --> WEB[Static Frontend]
    WEB --> API[FastAPI on container]
    API --> DB[(SQLite / Parquet volume)]
    API --> LLM[LLM API]
```

| Stage | Components |
|-------|------------|
| **Build** | Docker image with pre-ingested dataset OR ingest on first boot |
| **Run** | Single container; secrets from env |
| **Scale** | Stateless API; horizontal scale possible if dataset in shared volume |

---

## 14. Non-Functional Requirements

| Attribute | Target (guidance) |
|-----------|-------------------|
| **Availability** | Demo: best-effort; prod: 99% during business hours |
| **Latency** | Filter < 500ms; full request (with LLM) < 15s |
| **Scalability** | Dataset ~ thousands–tens of thousands of rows; in-memory OK |
| **Maintainability** | Modular layers per Section 4 |
| **Cost** | LLM calls only on user request; bounded candidates |

### Success criteria mapping (from context)

| Criterion | Architectural guarantee |
|-----------|-------------------------|
| Preferences honored | Filter engine enforces hard constraints |
| Ranked + explained | LLM engine + structured response schema |
| Readable output | Formatter + presentation cards |
| End-to-end pipeline | Ingest → filter → LLM → display (Sections 3, 8) |

---

## 15. Future Extensions

| Extension | Description |
|-----------|-------------|
| **Semantic search** | Embeddings over reviews/descriptions; hybrid with filters |
| **User accounts** | Save preferences and history |
| **Feedback loop** | Thumbs up/down to refine prompts |
| **Multi-location** | Compare restaurants across cities |
| **Maps integration** | Geo coordinates from dataset |
| **Caching layer** | Redis for repeated preference queries |
| **Evaluation harness** | LLM-judge or human rubric for recommendation quality |

---

## Appendix A: Component responsibility matrix

| Component | Ingest | Filter | Prompt | LLM | Format | Display |
|-----------|:------:|:------:|:------:|:---:|:------:|:-------:|
| Data Ingestion | ● | | | | | |
| Preprocessor | ● | | | | | |
| Restaurant Store | ● | ● | | | | |
| Filter Engine | | ● | | | | |
| Prompt Builder | | | ● | | | |
| LLM Client | | | | ● | | |
| Response Formatter | | | | | ● | |
| Presentation Layer | | | | | | ● |

---

## Appendix B: Reference documents

| Document | Path |
|----------|------|
| Project context | [`Docs/context.md`](./context.md) |
| Problem statement | [`Docs/ProblemStatement.txt`](./ProblemStatement.txt) |
| Dataset | [ManikaSaini/zomato-restaurant-recommendation](https://huggingface.co/datasets/ManikaSaini/zomato-restaurant-recommendation) |

---

*Last updated: architecture aligned with project context and Zomato milestone requirements.*
