# CasvuAI — Autonomous Content Intelligence Engine

CasvuAI is an AI-powered marketing pipeline that autonomously scrapes a brand's web presence, extracts a detailed **VoiceCard** (brand personality schema), generates GEO-SEO optimized marketing copy, predicts engagement using a trained ML model, and performs competitive content arbitrage — all from a single URL.

---

## 🚀 Features

- **Live Brand Scraping**: Given a URL, the agent searches for and scrapes blog posts, 'About' pages, social posts, and mission statements to capture true brand signal.
- **Dynamic VoiceCard Builder**: Uses GPT-4o to process scraped text and build a structured brand persona — quantifying tone axes (formal vs. casual), vocabulary rules, buyer personas, and content recipes.
- **GEO-SEO Optimized Content**: Applies the Master Prompt framework with citability rules (134–167 word sweet spot, answer-first patterns, low pronoun density) to generate copy that scores highly on AI search engines (Perplexity, ChatGPT, Gemini, Google AI Overviews).
- **ML Engagement Prediction**: A trained LightGBM classifier analyzes 22 structural NLP features of each generated post (hooks, readability, formatting, emoji density) and predicts the engagement tier (`low`, `medium`, `high`) with probability scores and actionable improvement advice.
- **🕵️ Spymaster — Competitive Content Arbitrage**: Scrapes competitor websites, scores their content with the ML predictor, reverse-engineers the winning topic and hook strategy, and automatically generates a counter-post in your brand's voice designed to outperform it.
- **Multilingual Transcreation**: Supports content generation and adaptation across multiple languages while preserving extracted brand voice.
- **Autonomous Trend Pipeline**: Background pipeline (Scout → Ear → Brain → Strategist) that monitors industry trends and produces strategic Content Briefs for the generator.
- **Streamlit Dashboard**: Interactive UI to launch the pipeline, visualize engagement predictions, run competitive analysis, and download generated content.

---

## 📂 Repository Structure

```text
casvu-ai/
├── app.py                          # Streamlit web application (main entry point)
├── requirements.txt                # Python dependencies
├── .env.example                    # Environment variable template
│
├── core/                           # Core generation logic
│   ├── generator.py                # LLM content generation + Master Prompt engine
│   └── spymaster.py                # Competitive content arbitrage (Harvest → Rank → Brief → Counter)
│
├── voice_card/                     # Brand identity extraction pipeline
│   ├── scraper.py                  # Stage 1: Multi-pass web scraper (SerpAPI + GPT-4o-mini filtering)
│   ├── builder.py                  # Stage 2: VoiceCard builder (raw text → structured Pydantic schema)
│   └── voice_card.py               # Pydantic models (VoiceCard, Persona, ToneProfile, Recipe, etc.)
│
├── engagement_model/               # ML engagement prediction module
│   ├── data/
│   │   ├── raw/                    # Raw scraped training data (CSV)
│   │   └── processed/             # Extracted NLP features (CSV)
│   ├── features/
│   │   └── extractor.py            # 22-feature NLP extractor (hooks, readability, formatting)
│   ├── training/
│   │   └── train.py                # LightGBM model training with cross-validation
│   ├── model/
│   │   └── engagement_model.pkl    # Trained model pipeline (StandardScaler + LGBMClassifier)
│   └── predictor.py                # Inference API — scores draft posts and returns tier + advice
│
├── content_engine/                 # Autonomous trend analysis pipeline
│   ├── main.py                     # Pipeline orchestrator
│   ├── scout/01_scout.py           # Generates intelligent industry search queries
│   ├── ear/02_ear.py               # Harvests real-time news via Exa AI search
│   ├── brain/03_brain.py           # Selects the most relevant trending topic
│   └── strategist/04_strategist.py # Writes a strategic Content Brief (Context JSON)
│
├── ui/
│   └── translations.py             # Localization dictionary (EN, FI, SV)
│
├── mock_brands/                    # Sample VoiceCard JSON files for testing
│   ├── bakery.json
│   ├── fashion.json
│   └── saas.json
│
└── data/                           # Cached scrape outputs for development
```

---

## 🛠️ Getting Started

### Prerequisites
- Python 3.10+
- An [OpenAI API key](https://platform.openai.com/api-keys) (required)
- A [SerpAPI key](https://serpapi.com/) (required for brand scraping)

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Environment Setup
Copy the example environment file and add your API keys:
```bash
cp .env.example .env
```

Required variables in `.env`:
```
OPENAI_API_KEY=sk-...
SERPAPI_KEY=...
```

Optional (for trend pipeline):
```
EXA_API_KEY=...
```

### 3. Run the Application
```bash
streamlit run app.py
```

This starts the dashboard at `http://localhost:8501`.

---

## 🧠 How the Pipeline Works

### Content Generation Flow
```
User enters URL
      │
      ▼
┌─────────────┐     ┌──────────────┐     ┌───────────────┐     ┌──────────────┐
│   Scraper   │────▶│   Builder    │────▶│   Generator   │────▶│  Predictor   │
│ (SerpAPI +  │     │ (GPT-4o →    │     │ (Master Prompt│     │ (LightGBM    │
│  BS4 + LLM) │     │  VoiceCard)  │     │  + VoiceCard) │     │  22 features)│
└─────────────┘     └──────────────┘     └───────────────┘     └──────────────┘
                                                                       │
                                                                       ▼
                                                              Tier + Probabilities
                                                              + Improvement Advice
```

1. **Scraping** (`voice_card/scraper.py`): Runs 4 search passes via SerpAPI to find the brand's homepage, blog posts, social content, and press coverage. Each page is fetched and filtered through GPT-4o-mini for signal quality.
2. **Voice Building** (`voice_card/builder.py`): The scraped text is fed into GPT-4o, which extracts a `VoiceCard` — a Pydantic schema containing tone sliders, vocabulary rules, buyer personas, pain points, and content recipes.
3. **Generation** (`core/generator.py`): The VoiceCard is injected into the Master Prompt (GEO-SEO citability rules + emotional persuasion framework) and sent to the LLM to produce the final copy.
4. **Prediction** (`engagement_model/predictor.py`): The generated post is scored by a LightGBM classifier trained on 22 structural NLP features — returning a tier (`low`/`medium`/`high`), probability distribution, and actionable improvement tips.

### Spymaster (Competitive Arbitrage) Flow
```
Competitor URLs
      │
      ▼
┌─────────────┐     ┌──────────────┐     ┌───────────────┐     ┌──────────────┐
│   Harvest   │────▶│    Rank      │────▶│  Extract      │────▶│  Counter-    │
│ (Scrape     │     │ (ML score    │     │  Brief        │     │  Program     │
│  competitors│     │  all chunks) │     │ (GPT-4o)      │     │ (Generator)  │
└─────────────┘     └──────────────┘     └───────────────┘     └──────────────┘
```

1. **Harvest**: Scrapes 1–3 competitor URLs using the same scraper infrastructure and splits content into ~150-word chunks.
2. **Rank**: Every chunk is scored by the ML predictor. The top-scoring competitor post is selected.
3. **Extract Brief**: A single GPT-4o call reverse-engineers the winning post — extracting the core topic, emotional angle, hook strategy, key phrases, and why it works.
4. **Counter-Program**: The Competitive Brief is fed into the generator alongside your brand's VoiceCard to produce a counter-post designed to outperform the competitor's content.

---

## 🤖 Engagement Model

The `engagement_model/` module is a complete ML pipeline:

| Component | File | Purpose |
|-----------|------|---------|
| Feature Extraction | `features/extractor.py` | Extracts 22 NLP features from raw post text |
| Training | `training/train.py` | Trains LightGBM with stratified CV and class balancing |
| Model Artifact | `model/engagement_model.pkl` | Serialized pipeline (scaler + classifier + label encoder) |
| Inference | `predictor.py` | Loads model once, scores any text string, returns tier + advice |

**Features extracted include:** hook detection, storytelling opener, list/bullet presence, emoji count & density, hashtag count, readability scores (Flesch-Kincaid), average sentence length, whitespace ratio, CTA detection, number usage, and more.

---

## 📦 Dependencies

| Package | Purpose |
|---------|---------|
| `streamlit` | Web dashboard UI |
| `openai` | GPT-4o / GPT-4o-mini for generation and analysis |
| `google-genai` | Gemini model support (optional provider) |
| `google-cloud-aiplatform` | Vertex AI support (optional provider) |
| `beautifulsoup4` | HTML parsing for web scraping |
| `python-dotenv` | Environment variable management |
| `pydantic` | Strict schema validation for VoiceCard |
| `pandas` | Data manipulation for ML pipeline |
| `exa-py` | Exa AI search for trend pipeline |
| `requests` | HTTP requests for scraping |
| `camoufox` | Browser automation (data collection tooling) |
| `playwright` | Browser engine for camoufox |

*ML dependencies (installed separately): `lightgbm`, `scikit-learn`, `textstat`, `emoji`*
