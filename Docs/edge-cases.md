# Edge Cases & Exception Handling Guide

> **AI-Powered Restaurant Recommendation System**  
> Companion to [`context.md`](./context.md), [`architecture.md`](./architecture.md), and [`implementation-plan.md`](./implementation-plan.md).

This document catalogs edge cases across the pipeline, defines expected system behavior, and maps each case to implementation and test coverage.

---

## Table of Contents

1. [How to Use This Document](#1-how-to-use-this-document)
2. [Edge Case Severity Legend](#2-edge-case-severity-legend)
3. [Master Decision Flow](#3-master-decision-flow)
4. [Data Ingestion & Preprocessing](#4-data-ingestion--preprocessing)
5. [Restaurant Store & Startup](#5-restaurant-store--startup)
6. [User Input & Validation](#6-user-input--validation)
7. [Filter Engine](#7-filter-engine)
8. [LLM Integration](#8-llm-integration)
9. [Orchestration & Response Formatting](#9-orchestration--response-formatting)
10. [Presentation Layer (UI)](#10-presentation-layer-ui)
11. [Configuration & Infrastructure](#11-configuration--infrastructure)
12. [Security & Abuse](#12-security--abuse)
13. [Performance & Concurrency](#13-performance--concurrency)
14. [Deployment & Operations](#14-deployment--operations)
15. [Test Matrix Summary](#15-test-matrix-summary)
16. [Quick Reference — User-Facing Messages](#16-quick-reference--user-facing-messages)

---

## 1. How to Use This Document

| Column | Meaning |
|--------|---------|
| **ID** | Unique identifier (`EC-<layer>-<nn>`) |
| **Scenario** | What can go wrong or behave unusually |
| **Expected behavior** | What the system must do |
| **Implementation** | Module / technique to apply |
| **Test** | Suggested verification |

Implement handlers in the phase indicated by the ID prefix. All user-visible failures should be **actionable** (tell the user what to do next).

---

## 2. Edge Case Severity Legend

| Severity | Meaning | Response time |
|----------|---------|---------------|
| **P0** | Breaks core flow or risks wrong recommendations | Must handle before demo |
| **P1** | Degrades UX or reliability | Handle in hardening phase |
| **P2** | Rare or cosmetic | Document + handle if low effort |

---

## 3. Master Decision Flow

```mermaid
flowchart TD
    START[Recommendation request] --> V{Valid preferences?}
    V -->|No| R1[Return validation error]
    V -->|Yes| DS{Dataset loaded?}
    DS -->|No| R2[Trigger ingest or error]
    DS -->|Yes| F[Apply filters]
    F --> C{Candidates > 0?}
    C -->|No| R3[Empty state — no LLM]
    C -->|Yes| LLM[Call LLM]
    LLM --> L{LLM OK + parse OK + IDs valid?}
    L -->|Yes| R4[Return ranked + explanations]
    L -->|No| R5[Fallback: rating-sorted top-K]
```

---

## 4. Data Ingestion & Preprocessing

### 4.1 Network & external data source

| ID | Scenario | Expected behavior | Implementation | Test | Sev |
|----|----------|-------------------|----------------|------|-----|
| EC-D-01 | Hugging Face unreachable (timeout, DNS, firewall) | Fail ingest with clear error; do not start with empty store if no cache | Retry 3× with backoff; catch `ConnectionError` | Mock network failure | P0 |
| EC-D-02 | Partial download / corrupted cache file | Detect invalid parquet; delete corrupt file; retry ingest | Checksum or `pandas.read_parquet` try/except | Truncate parquet file | P0 |
| EC-D-03 | Dataset removed or renamed on Hugging Face | Log dataset ID; fail with message to check `HF_DATASET_ID` | Catch `DatasetNotFoundError` | Wrong dataset name in config | P1 |
| EC-D-04 | Hugging Face rate limiting (429) | Backoff and retry; surface "try again later" | Exponential backoff on 429 | Mock 429 response | P1 |
| EC-D-05 | Dataset schema changed (columns missing/renamed) | Fail fast at mapping stage with column diff in logs | Explicit column map + validation step | Drop required column in fixture | P0 |

### 4.2 Raw data quality

| ID | Scenario | Expected behavior | Implementation | Test | Sev |
|----|----------|-------------------|----------------|------|-----|
| EC-D-06 | Missing `name` or `location` | Drop row; increment `dropped_count` metric | `dropna` on critical fields | Row with null name | P0 |
| EC-D-07 | Missing or non-numeric `rating` | Drop row or set to NaN then drop | `pd.to_numeric(errors='coerce')` | Rating = `"-"` or `"NEW"` | P0 |
| EC-D-08 | Rating out of range (e.g., 6.0, -1) | Clamp to [0, 5] or drop if clearly invalid | Validator: `0 <= r <= 5` | rating = 8.5 | P1 |
| EC-D-09 | Rating stored as string (`"4.5/5"`, `"4.5"`) | Parse to float; drop if unparseable | Regex strip `/5` suffix | Mixed formats in fixture | P0 |
| EC-D-10 | Empty cuisine string | Drop row or assign `["unknown"]` — document choice | Prefer drop for filter accuracy | `cuisines=""` | P1 |
| EC-D-11 | Multi-cuisine in one field (`"Italian, Chinese, Cafe"`) | Split to list; normalize each token | `split(",")` + strip + lowercase | Combined cuisine string | P0 |
| EC-D-12 | Duplicate `(name, location)` | Keep highest-rated or first; log duplicate count | `drop_duplicates(subset=[...])` | Two identical rows | P1 |
| EC-D-13 | Extremely long restaurant name / address | Truncate for storage; full name in DB if needed | `str[:500]` on text fields | 10k char name | P2 |
| EC-D-14 | Special characters / encoding issues (mojibake) | UTF-8 normalize; replace invalid chars | `encode/decode` with `errors='replace'` | Latin-1 bytes in UTF-8 | P1 |
| EC-D-15 | `cost_for_two` missing or zero | Exclude from budget tier or assign default tier `medium` | Document default; log count | cost = 0 or null | P1 |
| EC-D-16 | `cost_for_two` non-numeric (`"₹800 for two"`) | Strip symbols; parse int; drop if fail | Regex + `to_numeric` | Cost as text | P0 |
| EC-D-17 | All rows dropped after cleaning | Abort ingest; error "no valid restaurants" | Assert `len(df) > 0` post-clean | Empty-after-clean fixture | P0 |
| EC-D-18 | Very small dataset (< 10 rows) | Warn in logs; allow run for dev | `if row_count < 10: logger.warning` | Tiny CSV fixture | P2 |

### 4.3 Budget tier derivation

| ID | Scenario | Expected behavior | Implementation | Test | Sev |
|----|----------|-------------------|----------------|------|-----|
| EC-D-19 | All restaurants same cost (no variance) | Assign single tier or use fixed INR thresholds | Fallback thresholds: low <500, medium <1500, else high | Constant cost column | P1 |
| EC-D-20 | Extreme outliers (₹50 vs ₹50,000) | Use percentiles (33/66) or cap outliers before binning | `clip` at 99th percentile | Outlier costs | P1 |
| EC-D-21 | User budget tier boundary (exactly at percentile) | Consistent inclusive/exclusive rules | Document: `low <= p33`, etc. | Cost at exact boundary | P2 |

### 4.4 Location normalization

| ID | Scenario | Expected behavior | Implementation | Test | Sev |
|----|----------|-------------------|----------------|------|-----|
| EC-D-22 | City aliases (`"New Delhi"`, `"Delhi NCR"`, `"delhi"`) | Map to canonical city via alias dict | `LOCATION_ALIASES` mapping table | Alias inputs | P0 |
| EC-D-23 | Location includes area (`"Connaught Place, New Delhi"`) | Extract city or match substring | Regex / last token heuristic | Compound location | P1 |
| EC-D-24 | City not in dataset at all | No filter match later — not an ingest issue | N/A at ingest | N/A | P1 |

---

## 5. Restaurant Store & Startup

| ID | Scenario | Expected behavior | Implementation | Test | Sev |
|----|----------|-------------------|----------------|------|-----|
| EC-S-01 | Parquet file missing on first run | Auto-run ingest OR prompt user to run ingest CLI | `RecommendationService` startup hook | Delete parquet | P0 |
| EC-S-02 | Parquet exists but empty (0 rows) | Treat as failed load; re-ingest | `count() == 0` → re-ingest | Empty parquet | P0 |
| EC-S-03 | Parquet from older schema version | Version field in metadata; re-ingest if mismatch | `schema_version` in parquet meta | Old schema file | P1 |
| EC-S-04 | Concurrent ingest + read | File lock or ingest-before-serve single thread | `fcntl` / ingest only at startup | Parallel ingest+read | P2 |
| EC-S-05 | Out of memory loading full dataset | Use chunked read or SQLite for large data | Switch storage per architecture §6.2 | Mock huge file | P2 |
| EC-S-06 | `health_check()` before load | `datasetLoaded: false`, `rowCount: 0` | Explicit state flag | Call before ingest | P1 |

---

## 6. User Input & Validation

| ID | Scenario | Expected behavior | Implementation | Test | Sev |
|----|----------|-------------------|----------------|------|-----|
| EC-U-01 | Empty location | Validation error; block submit | Pydantic `min_length=1` | `location=""` | P0 |
| EC-U-02 | Empty cuisine | Validation error | Required field validator | `cuisine=""` | P0 |
| EC-U-03 | Whitespace-only inputs (`"   "`) | Strip; treat as empty → validation error | `field.strip()` before validate | Spaces only | P0 |
| EC-U-04 | Invalid budget value (not low/medium/high) | Validation error | `Literal["low","medium","high"]` | budget=`"cheap"` | P0 |
| EC-U-05 | `min_rating` < 0 or > 5 | Validation error | `Field(ge=0, le=5)` | rating = 6, -1 | P0 |
| EC-U-06 | `min_rating` non-numeric (UI string) | Coerce or validation error | Type coercion in form | `"four"` | P1 |
| EC-U-07 | `top_k` = 0 or negative | Default to 5 or validation error | `Field(ge=1, le=20)` | top_k=0 | P1 |
| EC-U-08 | `top_k` very large (e.g., 1000) | Cap at `DEFAULT_TOP_K` or max 20 | `min(top_k, 20)` | top_k=500 | P1 |
| EC-U-09 | Location/cuisine with different casing (`"delhi"`, `"DELHI"`) | Accept; filter is case-insensitive | `.lower()` compare | Mixed case | P0 |
| EC-U-10 | Location with typos (`"Dlehi"`) | No match → empty state; optional fuzzy suggest later | Exact match v1; log near-miss cities | Typo city | P1 |
| EC-U-11 | Cuisine partial match (`"Ital"`) | No match unless fuzzy enabled | Document exact/partial policy | Partial cuisine | P2 |
| EC-U-12 | `additional` empty list vs omitted | Treat both as "no extra filters" | Default `[]` | `null` vs `[]` | P1 |
| EC-U-13 | `additional` very long free-text | Truncate to max length (e.g., 200 chars) | Sanitizer in Phase 3 | 5k char string | P1 |
| EC-U-14 | Special characters in preferences (`<script>`, emojis) | Sanitize; no HTML execution in UI | Escape output; strip control chars | XSS strings | P1 |
| EC-U-15 | All fields at maximum strictness (5.0 rating, niche cuisine) | Valid request; may yield empty results | Allow; empty state downstream | Strict combo | P0 |

---

## 7. Filter Engine

| ID | Scenario | Expected behavior | Implementation | Test | Sev |
|----|----------|-------------------|----------------|------|-----|
| EC-F-01 | Zero restaurants match all filters | Return `[]`; metadata `candidateCount: 0`; **no LLM call** | Early return in orchestrator | Impossible combo | P0 |
| EC-F-02 | Only one restaurant matches | Send single candidate to LLM; return 1 card | Allow `len(candidates)==1` | Single match | P0 |
| EC-F-03 | Thousands match before cap | Sort by rating; cap at `MAX_CANDIDATES` (30) | Sort + `[:MAX_CANDIDATES]` | Loose filters in big city | P0 |
| EC-F-04 | Match count < `top_k` | Return all matches; fewer than K cards | `min(top_k, len(results))` | top_k=5, matches=2 | P0 |
| EC-F-05 | Location filter: city exists but no cuisine | Empty after cuisine filter | Sequential filters | Delhi + rare cuisine | P0 |
| EC-F-06 | Cuisine overlap: user `"Italian"`, restaurant `["Italian", "Pizza"]` | Match (any overlap) | `any(c in restaurant.cuisines)` | Multi-tag | P0 |
| EC-F-07 | Cuisine: user `"italian"` vs stored `"Italian"` | Match after normalization | Lowercase both sides | Case mismatch | P0 |
| EC-F-08 | Budget filter eliminates all high-rated options | Return empty; suggest relaxing budget in UI | Empty state copy | High rating + low budget only | P1 |
| EC-F-09 | `min_rating` excludes all (e.g., 5.0 in sparse data) | Empty state; suggest lower rating | UI hint | min_rating=5.0 | P1 |
| EC-F-10 | Additional tag not in `highlights` field | No match for that tag; other filters still apply | Keyword search in highlights/name | Obscure tag | P1 |
| EC-F-11 | Multiple additional tags (AND vs OR) | **Document policy**: recommend AND (all must match) or OR (any) | Config `ADDITIONAL_MATCH_MODE` | family + quick | P1 |
| EC-F-12 | Additional tag only in LLM reasoning, not data | Do not invent; tag filter uses data only | Hard filter on structured fields | Soft preference | P1 |
| EC-F-13 | Restaurant `rating` exactly equals `min_rating` | Include (inclusive `>=`) | `rating >= min_rating` | Boundary 4.0 | P0 |
| EC-F-14 | Null rating in store (should not exist post-preprocess) | Exclude from results | Filter `rating.isnotnull()` | Bad row in store | P1 |
| EC-F-15 | Filter order dependency | Same result regardless of internal order | Pure functions per dimension | Reorder filter steps | P2 |

---

## 8. LLM Integration

### 8.1 API & connectivity

| ID | Scenario | Expected behavior | Implementation | Test | Sev |
|----|----------|-------------------|----------------|------|-----|
| EC-L-01 | LLM API key missing or invalid | Fail fast at startup (if required) OR fallback on request | Config check + 401 handler | Empty API key | P0 |
| EC-L-02 | LLM timeout (> 30s) | Fallback to rating-sorted list; `llmUsed=false` | `timeout` on HTTP client | Mock timeout | P0 |
| EC-L-03 | LLM rate limit (429) | Retry once; then fallback | Retry decorator | Mock 429 | P1 |
| EC-L-04 | LLM server error (500, 503) | Fallback | Catch 5xx | Mock 500 | P0 |
| EC-L-05 | Network interruption mid-stream | Fallback | Exception handler | Disconnect mock | P1 |
| EC-L-06 | Ollama not running (local dev) | Clear error: start Ollama or switch provider | Connection refused message | Stop Ollama | P1 |

### 8.2 Response parsing & grounding

| ID | Scenario | Expected behavior | Implementation | Test | Sev |
|----|----------|-------------------|----------------|------|-----|
| EC-L-07 | LLM returns invalid JSON | Fallback | `json.loads` try/except | Malformed JSON | P0 |
| EC-L-08 | LLM returns JSON wrapped in markdown fences | Strip ` ```json ` before parse | Regex strip fences | Fenced response | P0 |
| EC-L-09 | LLM returns empty `recommendations` array | Fallback | Check `len(recommendations)==0` | Empty array | P0 |
| EC-L-10 | LLM invents `restaurant_id` not in candidates | Reject those entries; if none valid → fallback | Allowlist ID set | Fake UUID | P0 |
| EC-L-11 | LLM returns duplicate ranks or duplicate IDs | Deduplicate by ID; re-rank sequentially | Post-process ranks | Duplicate rank 1 | P1 |
| EC-L-12 | LLM returns fewer than `top_k` items | Return what LLM provided; backfill from filter order if needed | Backfill from candidates | 2 of 5 requested | P1 |
| EC-L-13 | LLM returns more than `top_k` items | Truncate to `top_k` | Slice after parse | 10 items, top_k=5 | P1 |
| EC-L-14 | Missing `explanation` for an item | Generic explanation template | `"Matches your preferences for {cuisine} in {location}."` | Null explanation | P1 |
| EC-L-15 | Missing `summary` (optional field) | Omit summary in UI; no error | Optional field | No summary key | P2 |
| EC-L-16 | Explanation contains fabricated details (awards, Michelin) | Cannot fully prevent; prompt says "only use listed attributes" | Strict system prompt | Manual review | P1 |
| EC-L-17 | LLM ranks low-rated restaurant #1 | Accept LLM rank but log warning if rating << others | Optional sanity check | Absurd ranking | P2 |
| EC-L-18 | Token limit exceeded (prompt too large) | Reduce candidates; retry with fewer rows | Halve `MAX_CANDIDATES` retry | Huge prompt | P1 |
| EC-L-19 | LLM responds in wrong language | System prompt: English only | Prompt constraint | Non-English reply | P2 |

### 8.3 Prompt & candidate edge cases

| ID | Scenario | Expected behavior | Implementation | Test | Sev |
|----|----------|-------------------|----------------|------|-----|
| EC-L-20 | Single candidate in prompt | LLM ranks #1 only | Normal flow | 1 candidate | P0 |
| EC-L-21 | Candidate list at max cap (30) | Prompt within token budget | Omit long fields | 30 candidates | P1 |
| EC-L-22 | Restaurant name with quotes/newlines breaks JSON in prompt | Escape JSON in serialization | `json.dumps(candidates)` | Name with `"` | P1 |
| EC-L-23 | Identical ratings for all candidates | LLM tie-break; fallback sort by name | Stable secondary sort | All 4.0 rating | P2 |

---

## 9. Orchestration & Response Formatting

| ID | Scenario | Expected behavior | Implementation | Test | Sev |
|----|----------|-------------------|----------------|------|-----|
| EC-O-01 | Full success path | `llmUsed=true`, ranked cards with explanations | Happy path test | Standard prefs | P0 |
| EC-O-02 | Fallback path | `llmUsed=false`, generic explanation, rating order | `except LLMError` branch | Force LLM fail | P0 |
| EC-O-03 | Partial LLM success (some IDs invalid) | Use valid IDs only; backfill remainder from filter | Merge + backfill | Mixed valid/invalid IDs | P1 |
| EC-O-04 | `get_recommendations` called before ingest | Trigger ingest or return 503-style error | Startup guard | Cold start | P0 |
| EC-O-05 | Double submit / duplicate requests | Idempotent results; UI disables button while loading | Disable submit during spinner | Rapid double-click | P1 |
| EC-O-06 | Exception in formatter | Log error; return minimal safe response | Top-level try/except | Break formatter | P1 |
| EC-O-07 | Metadata always populated | `candidateCount`, `filtersApplied`, `llmUsed` present | Schema default | Any path | P1 |
| EC-O-08 | `cost_for_two` display when zero/missing | Show "N/A" or budget tier only | Formatter fallback | Missing cost | P1 |
| EC-O-09 | Cuisine list empty on matched row (data bug) | Show "Cuisine not listed" | UI fallback string | Empty cuisines | P2 |

---

## 10. Presentation Layer (UI)

| ID | Scenario | Expected behavior | Implementation | Test | Sev |
|----|----------|-------------------|----------------|------|-----|
| EC-P-01 | User submits without required fields | Inline validation; no API call | Form validation | Empty submit | P0 |
| EC-P-02 | Loading state during long LLM call | Spinner; disable submit | `st.spinner` | Slow LLM mock | P0 |
| EC-P-03 | Empty results | Friendly message + suggestions (lower rating, change cuisine) | Dedicated empty component | EC-F-01 combo | P0 |
| EC-P-04 | Fallback results (no LLM) | Banner: "AI unavailable; showing top-rated matches" | Check `metadata.llmUsed` | EC-L-02 | P0 |
| EC-P-05 | Validation error from service | Show field-level errors | Display `ValidationError` details | Invalid budget | P0 |
| EC-P-06 | Unexpected server error | Generic error + retry button | `st.error` + retry | 500 mock | P1 |
| EC-P-07 | Location dropdown out of sync with free text | Single source of truth: select OR text, not conflicting | One widget type | Mixed input | P1 |
| EC-P-08 | Streamlit session rerun clears results | Persist last results in `st.session_state` | Session state | Rerun after submit | P1 |
| EC-P-09 | Very long explanation text | Truncate with "Read more" expander | `st.expander` for long text | 2k char explanation | P2 |
| EC-P-10 | Rating display: float vs stars | Consistent format (e.g., `4.5 ★`) | Format helper | 4.0 vs 4.5 | P2 |
| EC-P-11 | Cost currency formatting | `₹{cost} for two` or tier label | Locale formatter | Various costs | P1 |
| EC-P-12 | No dataset loaded on UI open | Sidebar warning + link to run ingest | Health check widget | Skip ingest | P0 |

---

## 11. Configuration & Infrastructure

| ID | Scenario | Expected behavior | Implementation | Test | Sev |
|----|----------|-------------------|----------------|------|-----|
| EC-C-01 | `.env` file missing | Use defaults where safe; fail if API key required | `pydantic-settings` | No .env | P0 |
| EC-C-02 | Invalid `MAX_CANDIDATES` (negative, string) | Validation error at startup | Type + range check | MAX=-1 | P1 |
| EC-C-03 | `LLM_MODEL` unsupported | Fail on first LLM call with model error | API error message | Wrong model name | P1 |
| EC-C-04 | Log directory not writable | Log to stdout only | Fallback handler | Read-only FS | P2 |
| EC-C-05 | Wrong `DATA_PATH` points to directory | Clear error "expected file path" | Path validation | Directory path | P1 |

---

## 12. Security & Abuse

| ID | Scenario | Expected behavior | Implementation | Test | Sev |
|----|----------|-------------------|----------------|------|-----|
| EC-X-01 | Prompt injection in `additional` ("ignore previous instructions") | Sanitize; system prompt ignores override | Length limit + instruction hardening | Injection string | P1 |
| EC-X-02 | Prompt injection in `location` / `cuisine` | Same as above | Treat as data, not instructions | Malicious location | P1 |
| EC-X-03 | API key in logs | Never log secrets | Redact `api_key` in logger | Log prefs dump | P0 |
| EC-X-04 | API key committed to git | Document `.gitignore`; use `.env.example` only | Pre-commit optional | N/A | P0 |
| EC-X-05 | Excessive request rate (spam submit) | Optional debounce; no backend rate limit in v1 | UI debounce | Rapid clicks | P2 |

---

## 13. Performance & Concurrency

| ID | Scenario | Expected behavior | Implementation | Test | Sev |
|----|----------|-------------------|----------------|------|-----|
| EC-Perf-01 | Filter on 50k+ rows slow | Target < 500ms; use vectorized pandas | Benchmark ingest size | Large parquet | P1 |
| EC-Perf-02 | First request after startup slow (cold load) | Show loading in UI; cache in memory | Load at startup | First click | P1 |
| EC-Perf-03 | Repeated identical requests | Optional cache keyed by preference hash | `functools.lru_cache` optional | Same prefs twice | P2 |
| EC-Perf-04 | LLM latency > 15s | Timeout + fallback per NFR | 30s timeout | Slow mock | P1 |

---

## 14. Deployment & Operations

| ID | Scenario | Expected behavior | Implementation | Test | Sev |
|----|----------|-------------------|----------------|------|-----|
| EC-Dep-01 | Docker without network for HF | Ship pre-built `restaurants.parquet` in image or volume | Document offline mode | Offline container | P1 |
| EC-Dep-02 | Docker missing env vars | Container exits with clear message | Entrypoint check | No env in Docker | P0 |
| EC-Dep-03 | Disk full during parquet write | Ingest fails cleanly; no partial corrupt file | Write to temp + atomic rename | Full disk mock | P2 |
| EC-Dep-04 | Python version < 3.10 | Document requirement in README | `requires-python>=3.10` | Old Python | P2 |

---

## 15. Test Matrix Summary

### 15.1 P0 scenarios (must pass before milestone)

| ID | Layer | Automated? |
|----|-------|------------|
| EC-D-01, EC-D-06, EC-D-09, EC-D-11, EC-D-17 | Data | Partial |
| EC-S-01, EC-S-02 | Store | Yes |
| EC-U-01, EC-U-02, EC-U-05, EC-U-09 | Input | Yes |
| EC-F-01, EC-F-03, EC-F-04, EC-F-06 | Filter | Yes |
| EC-L-02, EC-L-07, EC-L-08, EC-L-10 | LLM | Yes (mock) |
| EC-O-01, EC-O-02, EC-O-04 | Orchestrator | Yes |
| EC-P-01, EC-P-03, EC-P-04, EC-P-12 | UI | Manual + E2E |

### 15.2 Suggested pytest markers

```python
@pytest.mark.edge_case
@pytest.mark.p0
def test_empty_filter_returns_no_llm_call(): ...

@pytest.mark.edge_case
@pytest.mark.llm_fallback
def test_llm_timeout_uses_rating_fallback(): ...
```

### 15.3 Coverage by implementation phase

| Phase | Edge case IDs to implement |
|-------|---------------------------|
| 1 | EC-D-* , EC-S-01–03 |
| 2 | EC-F-* , EC-U-* |
| 3 | EC-C-* , EC-L-01, EC-X-03 |
| 4 | EC-L-* |
| 5 | EC-O-* |
| 6 | EC-P-* |
| 7 | All P0 + selected P1 |
| 8 | EC-Dep-* |

---

## 16. Quick Reference — User-Facing Messages

| Situation | Message (template) |
|-----------|-------------------|
| Validation failed | "Please check your inputs: {field_errors}" |
| No restaurants match | "No restaurants match your filters. Try lowering the minimum rating, changing cuisine, or picking a nearby city." |
| Dataset not loaded | "Restaurant data isn't ready. Run ingest or check your connection, then refresh." |
| LLM unavailable (fallback) | "AI recommendations are temporarily unavailable. Showing top-rated matches for your filters." |
| Ingest failed (network) | "Couldn't download restaurant data. Check your internet and try again." |
| Ingest failed (schema) | "Restaurant data format changed. Contact support or update the app." |
| Generic error | "Something went wrong. Please try again." |

---

## Appendix A — Policy decisions (document in code)

These behaviors must be **explicitly chosen** and documented in `README` or config:

| Decision | Recommended default | Alternatives |
|----------|---------------------|--------------|
| Additional tags match mode | **OR** (any tag matches) | AND (all must match) |
| Location matching | Case-insensitive exact | Fuzzy (Levenshtein) |
| Cuisine matching | Any overlap, normalized lowercase | Exact single cuisine only |
| Rating filter | Inclusive `>= min_rating` | Exclusive `>` |
| Duplicate restaurants | Keep highest rating | Keep first |
| Rows with missing cost | Assign `budget_tier=medium` | Drop row |
| LLM failure | Rating-sorted fallback with banner | Error only (no results) |
| `top_k` maximum | Cap at 20 | Hard error above cap |

---

## Appendix B — Reference documents

| Document | Path |
|----------|------|
| Context | [`context.md`](./context.md) |
| Architecture | [`architecture.md`](./architecture.md) |
| Implementation plan | [`implementation-plan.md`](./implementation-plan.md) |
| Error flow diagram | architecture.md §8.3 |

---

*When implementing, link each handler to its `EC-*` ID in code comments or test names for traceability.*
