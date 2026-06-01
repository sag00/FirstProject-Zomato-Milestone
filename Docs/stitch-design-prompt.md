# Google Stitch Frontend Design Prompt

This document contains a structured prompt ready to be given to **Google Stitch** to generate a premium frontend design for the Zomato AI Restaurant Recommender system.

---

## The Prompt

```markdown
# Role & Task
You are an expert UI/UX designer and frontend developer. Design and implement a premium, state-of-the-art web interface for an "AI-Powered Restaurant Recommendation System" (inspired by Zomato's aesthetic but modernized with sleek dark mode and glassmorphism).

The system uses a rule-based database filter (first stage) to narrow down restaurant candidates, then passes them to a Large Language Model (second stage) to rank, explain, and summarize choices for the user.

---

# Visual Design & Theme Guidelines
1. Theme: Sleek, high-contrast Dark Mode (obsidian/slate background, e.g., `#0F0F12` and `#1A1A22`).
2. Accent Palette:
   - Zomato Crimson Red: `#E23744` / `#FF4757` (primary buttons, active states, key branding).
   - Emerald Green: `#2ED573` (high ratings, success states).
   - Sapphire Blue / Cyan: `#70A1FF` / `#10AC84` (budget badges, secondary filters).
3. Typography: Premium, clean sans-serif (e.g., 'Outfit' or 'Inter' via Google Fonts). Use strong hierarchical weights (e.g., light 300, regular 400, semibold 600, extra bold 800) to ensure high readability.
4. Styling Elements:
   - Glassmorphism for containers (subtle backdrop-filter blur, thin translucent borders, soft glowing shadows).
   - Smooth transition states (hover effects on cards scaling up by 1.02x, border color glows, micro-interactions on forms).
   - Loading skeletons and animated spinner for the LLM reasoning step.

---

# Functional Layout & Component Specification

### 1. Header Banner
- Sleek gradient background (`linear-gradient(135deg, #FF4B2B 0%, #FF416C 100%)`).
- Title: "🍽️ Zomato AI-Powered Recommender".
- Subtitle: "Personalized restaurant recommendations powered by semantic reasoning and verified metadata".

### 2. Sidebar / Dashboard Panel
- Health Checks: A dynamic connection indicator (e.g., "✅ Dataset Loaded Successfully", "Total Restaurants: 9,500+").
- An "Ingest Dataset Now" button with a loading spinner to trigger data ingestion from Hugging Face (`ManikaSaini/zomato-restaurant-recommendation`).
- Engine Settings Status: Read-only display showing the active LLM Provider, LLM Model, and candidate limits.

### 3. Preferences Intake Form
- Location Selector: Searchable dropdown/combobox for dynamically loaded cities.
- Cuisine Selector: Searchable dropdown for cuisines.
- Budget Segment: Segmented control or styled card selectors for:
  * Low (Under ₹500 for two)
  * Medium (₹500 - ₹1500 for two)
  * High (Over ₹1500 for two)
- Minimum Rating Slider: A range slider with an active star indicator (`★ 0.0 - 5.0`).
- Top-K Slider: Choose results count (1 to 15).
- Vibe / Highlight Keywords: An interactive tag-input field (maximum 10 tags, 200 characters total) where users can add keywords (e.g., "rooftop", "family-friendly", "quiet", "dessert").
- Primary Call to Action: A prominent button labeled "✨ Find My Recommendations" with a subtle hover glow.

### 4. Results Section (Output Interface)
- AI Summary Card: A clean, rounded info-box presenting a generated summary overview of the recommendations (e.g., "💡 Recommendation Summary: Based on your love for wood-fired pizzas, here are top spots in Indiranagar...").
- Ranked Recommendation Cards:
  - Rank Badge: Prominent badges for Rank #1 (Gold theme), Rank #2 (Silver theme), Rank #3 (Bronze theme), and Rank #4+ (Standard accent theme).
  - Restaurant Name & Meta: Left-aligned bold name, with green rating badge (`★ 4.5`) and cost indicator (`Est: ₹800 for two`).
  - Details Row: Badges for Location, Cuisines list, and Highlights tags.
  - Address Sub-text: Italics representation of full address.
  - AI Rationale Block: An offset box styled with a left border highlight (Zomato Red) and light background tint, housing the AI-generated paragraph explaining why this specific restaurant fits the user's criteria.

### 5. Fallback & Empty States
- Custom error states when the AI service is unreachable, showing a friendly warning banner indicating "Recommendations are served from our standard rating-sorted backup database."
- Empty state visual with helper text to "Try widening your rating or budget filters" if no results match.

---

# Output Deliverables
Please generate the complete HTML, CSS (using Vanilla CSS custom properties for standard styles, avoiding unstyled browser defaults), and Javascript logic/React code necessary to build this interface. Ensure the layout is highly responsive and looks premium.
```
