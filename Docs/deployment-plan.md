# Streamlit Deployment Plan

This document outlines the step-by-step procedure to deploy the **Zomato AI Restaurant Recommender** to the **Streamlit Community Cloud**.

---

## 1. Prerequisites
Before deploying, make sure you have:
* A **GitHub** account.
* A **Streamlit Community Cloud** account (linked to your GitHub account).
* Access to your Groq or OpenAI API key (whichever you are using for the LLM).

---

## 2. Project File Structure Check
Ensure that the repository contains the following files in the root directory before pushing to GitHub:
```
zomato-recommendation/
├── app/
│   └── streamlit_app.py      # Streamlit Main App entry point
├── src/                      # Source packages (domain, service, infrastructure)
├── requirements.txt          # Python dependencies
├── .gitignore                # Git ignore rules
└── Docs/                     # Documentation files
```

### Dependency Verification (`requirements.txt`)
Confirm that `requirements.txt` has all the packages needed to run the app:
```text
pandas>=2.0
datasets>=2.14
pyarrow>=14.0
pydantic>=2.0
pydantic-settings>=2.0
python-dotenv>=1.0
openai>=1.0
streamlit>=1.20.0
```

### Git Ignored Files (`.gitignore`)
Verify that local caching directories and secrets are excluded from Git:
```text
.env
data/
.pytest_cache/
.venv/
__pycache__/
```

---

## 3. Deployment Steps

### Step 1: Push Your Code to GitHub
1. Create a new repository on GitHub (public or private).
2. Initialize Git locally and push the main branch:
   ```bash
   git init
   git add .
   git commit -m "Initial commit for Streamlit deployment"
   git branch -M main
   git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO_NAME.git
   git push -u origin main
   ```

### Step 2: Set Up the Streamlit Community Cloud
1. Go to [share.streamlit.io](https://share.streamlit.io/) and log in using your GitHub account.
2. Click the **"New app"** button in the upper-right corner.
3. In the deployment form, fill in:
   - **Repository**: `YOUR_USERNAME/YOUR_REPO_NAME`
   - **Branch**: `main`
   - **Main file path**: `app/streamlit_app.py`

### Step 3: Configure Environment Secrets
Streamlit Community Cloud provides an encrypted secrets management panel to host your API keys and environment configurations without checking them into your repository.

1. Click on **"Advanced settings..."** at the bottom of the deployment form.
2. Locate the **"Secrets"** text area.
3. Paste the contents of your `.env` configuration (excluding local path overrides if you want them defaults) in TOML format:
   ```toml
   HF_DATASET_ID = "ManikaSaini/zomato-restaurant-recommendation"
   DATA_PATH = "data/restaurants.parquet"
   LLM_PROVIDER = "groq"
   LLM_API_KEY = "your-groq-api-key-here"
   LLM_MODEL = "llama-3.1-8b-instant"
   LLM_TIMEOUT_SECONDS = 30
   LLM_MAX_RETRIES = 3
   LLM_RETRY_BACKOFF_SECONDS = 2
   MAX_CANDIDATES = 30
   DEFAULT_TOP_K = 5
   SCHEMA_VERSION = 1
   BUDGET_LOW_MAX = 500
   BUDGET_MEDIUM_MAX = 1500
   LOG_LEVEL = "INFO"
   ```
4. Click **"Save"**.

### Step 4: Launch and Ingest
1. Click **"Deploy!"**.
2. Streamlit will spin up a container, install the dependencies listed in your `requirements.txt`, and start the app.
3. **Database Ingestion on First Boot**:
   Since the `data/` folder is gitignored, the app container starts without the pre-cached Parquet database. The app is designed to automatically detect this condition on startup and trigger the ingestion pipeline (`IngestionPipeline`) to download and preprocess the Zomato Hugging Face dataset.
   * *Note*: If ingestion fails or takes too long, you can trigger it manually via the sidebar dashboard's **"Ingest Dataset Now"** button.

---

## 4. Verification & Health Monitoring
Once the app status changes to **"Active"**:
1. Check the sidebar metrics to ensure `Total Restaurants` displays approximately **9,245** loaded spots.
2. Test a basic search (e.g. Italian in Indiranagar) and verify that LLM-based recommendations and rationales are rendered.
3. Use the Streamlit **"Manage app"** menu in the bottom-right corner of the web page to view real-time logs and handle any potential API key rate limits or network issues.
