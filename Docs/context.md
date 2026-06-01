# Project Context: AI-Powered Restaurant Recommendation System

## Overview

Build an **AI-powered restaurant recommendation service** inspired by **Zomato**. The system combines **structured restaurant data** with a **Large Language Model (LLM)** to produce personalized, human-like restaurant suggestions from user preferences.

---

## Objective

Design and implement an application that:

1. Accepts user preferences (location, budget, cuisine, ratings, and more)
2. Uses a real-world restaurant dataset
3. Leverages an LLM for personalized, natural-language recommendations
4. Displays clear, useful results to the user

---

## System Workflow

### 1. Data Ingestion

| Item | Detail |
|------|--------|
| **Source** | Zomato dataset on Hugging Face |
| **URL** | https://huggingface.co/datasets/ManikaSaini/zomato-restaurant-recommendation |
| **Tasks** | Load and preprocess the dataset |
| **Fields to extract** | Restaurant name, location, cuisine, cost, rating, and other relevant attributes |

### 2. User Input

Collect preferences including:

| Preference | Examples |
|------------|----------|
| **Location** | Delhi, Bangalore |
| **Budget** | low, medium, high |
| **Cuisine** | Italian, Chinese |
| **Minimum rating** | Numeric threshold |
| **Additional** | family-friendly, quick service, etc. |

### 3. Integration Layer

- Filter and prepare restaurant data based on user input
- Pass structured, filtered results into an LLM prompt
- Design a prompt that helps the LLM **reason** and **rank** options

### 4. Recommendation Engine

Use the LLM to:

- **Rank** restaurants
- **Explain** why each recommendation fits the user
- **Optionally** summarize the overall choice set

### 5. Output Display

Present top recommendations in a user-friendly format with:

- Restaurant name
- Cuisine
- Rating
- Estimated cost
- AI-generated explanation

---

## Architecture (Logical Flow)

```
[Hugging Face Dataset]
        ↓
   Data Ingestion & Preprocessing
        ↓
   User Preferences (UI / Input)
        ↓
   Filter & Structure Relevant Restaurants
        ↓
   LLM Prompt (ranking + reasoning)
        ↓
   Recommendation Engine (LLM)
        ↓
   Formatted Output to User
```

---

## Key Technical Components

| Component | Role |
|-----------|------|
| **Dataset** | Ground truth for restaurants (structured fields) |
| **Preprocessor** | Clean and normalize data; extract required columns |
| **Filter layer** | Match restaurants to location, budget, cuisine, rating, extras |
| **LLM** | Ranking, explanations, optional summary |
| **Presentation layer** | Show top picks with metadata and AI rationale |

---

## Success Criteria

- Recommendations reflect **user-stated** location, budget, cuisine, and rating constraints
- Results are **ranked** and **explained** in natural language, not only raw filtered rows
- Output is **readable** and actionable (name, cuisine, rating, cost, explanation)
- Pipeline is end-to-end: **ingest → input → filter → LLM → display**

---

## External References

- **Dataset**: [ManikaSaini/zomato-restaurant-recommendation](https://huggingface.co/datasets/ManikaSaini/zomato-restaurant-recommendation) on Hugging Face

---

## Source Document

This context is derived from `Docs/ProblemStatement.txt` (Zomato milestone problem statement).
