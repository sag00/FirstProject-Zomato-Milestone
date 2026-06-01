# Zomato AI Restaurant Recommendation System

AI-powered restaurant recommendations using the Zomato Hugging Face dataset, structured filtering, and LLM ranking.

## Prerequisites

- Python 3.10+
- Internet access (first ingest downloads from Hugging Face)

## Setup

```bash
cd "d:\Zomato Milestone"
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

## Phase 1 — Data ingestion

Download, preprocess, and cache restaurants to Parquet:

```bash
python -m src.ingestion.cli ingest
```

Force re-download and overwrite cache:

```bash
python -m src.ingestion.cli ingest --force
```

Check data store health:

```bash
python -m src.ingestion.cli health
```

Output is written to `data/restaurants.parquet` (gitignored).

## Phase 3 — Infrastructure (config, logging, LLM client)

Validate LLM configuration:

```bash
python -m src.infrastructure.cli check-llm --provider mock
python -m src.infrastructure.cli check-llm --provider mock --ping
```

Environment variables (see `.env.example`):

| Variable | Description |
|----------|-------------|
| `LLM_PROVIDER` | `openai`, `ollama`, or `mock` |
| `LLM_API_KEY` | Required for OpenAI |
| `LLM_TIMEOUT_SECONDS` | Request timeout (default 30) |
| `OLLAMA_BASE_URL` | Ollama server URL for local dev |
| `LOG_LEVEL` | `DEBUG`, `INFO`, etc. |

## Phase 2 — Filter restaurants (no LLM)

Filter cached data using JSON preferences:

```bash
python -m src.domain.cli filter --prefs "{\"location\":\"delhi\",\"budget\":\"medium\",\"cuisine\":\"italian\",\"min_rating\":4.0}"
```

Or use a preferences file:

```bash
python -m src.domain.cli filter --prefs-file tests/fixtures/sample_preferences.json
```

JSON output:

```bash
python -m src.domain.cli filter --prefs-file tests/fixtures/sample_preferences.json --json
```

## Run tests

```bash
pytest
```

## Project structure

```
src/
  config.py              # Environment settings
  domain/
    models.py            # Restaurant, UserPreferences, etc.
    filter_engine.py     # Deterministic preference filtering
    cli.py               # filter command
  infrastructure/
    logging_config.py    # Structured log helpers
    sanitization.py      # Prompt-injection guards
    llm/                 # LLMClient, OpenAI, Ollama, mock
  ingestion/
    loader.py            # Hugging Face dataset loader
    preprocessor.py      # Clean & normalize rows
    repository.py        # Parquet persistence
    pipeline.py          # Ingest orchestration
    cli.py               # ingest / health commands
tests/                   # Unit tests (offline fixtures)
Docs/                    # Architecture & implementation docs
```

## Documentation

- [context.md](Docs/context.md)
- [architecture.md](Docs/architecture.md)
- [implementation-plan.md](Docs/implementation-plan.md)
- [edge-cases.md](Docs/edge-cases.md)
