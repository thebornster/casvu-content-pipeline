# CasvuAI — Autonomous Content Engine

CasvuAI is an advanced marketing pipeline designed to autonomously analyze a brand's web presence, extract a highly detailed **VoiceCard**, and generate GEO-SEO (Generative Engine Optimization) marketing copy tailored to specific target audiences and channels. 

The pipeline dynamically crawls a given URL, uses AI to distill the brand's unique personality and tone into a structured schema, and then applies a Master Prompt framework to generate highly citable, platform-optimized content.

---

## 🚀 Features

- **Live Brand Web Scraping**: Given a domain, the agent automatically searches for and scrapes blog posts, 'About' pages, and mission statements to capture true brand signal.
- **Dynamic VoiceCard Builder**: Uses AI to process the scraped text and build a structured persona of the brand, quantifying tone axes (e.g., formal vs. casual) and extracting brand-specific vocabulary.
- **GEO-SEO Optimized Content**: Uses the "Master Prompt" engine to generate marketing copy that scores highly on AI search engine citability metrics (e.g., Perplexity, ChatGPT, Gemini).
- **Multilingual Support**: Supports transcreation (not just direct translation) into multiple languages while preserving the extracted brand voice.
- **Engagement Prediction Model**: A machine learning pipeline that analyzes the structural NLP features of draft posts (hooks, formatting, readability) to predict potential engagement tiers before publishing.
- **Streamlit Dashboard**: A sleek user interface to launch the pipeline and visualize the generated copy, SEO scores, and visual DNA.

---

## 📂 Repository Structure

The project is organized into modular domains:

```text
casvu-ai/
├── app.py                # Main Streamlit web application entry point
├── requirements.txt      # Project dependencies
├── core/
│   └── generator.py      # The Content Engine (talks to LLMs to generate copy)
├── voice_card/
│   ├── scraper.py        # Stage 1: AI Agent web scraper (SerpAPI + BeautifulSoup)
│   ├── builder.py        # Stage 2: VoiceCard builder (Extracts identity from text)
│   ├── voice_card.py     # Pydantic models defining the VoiceCard schema
│   └── __init__.py       # Package definition
├── content_engine/       # Pipeline for daily trend analysis (Scout, Ear, Brain, Strategist)
├── engagement_model/     # Machine learning module for predicting LinkedIn post engagement
│   ├── scraper/          # Tools for collecting LinkedIn post data via browser automation
│   ├── data/             # Raw and processed datasets (CSV)
│   ├── features/         # NLP feature extraction logic (extractor.py)
│   ├── training/         # Model training scripts
│   ├── model/            # Saved ML models (.pkl)
│   └── predictor.py      # Inference script to score draft posts
├── ui/
│   └── translations.py   # Localization dictionary for the Streamlit dashboard
├── docs/
│   └── phase1_master_prompt.md # The core GEO-SEO prompt engineering strategy
└── mock_brands/          # JSON samples of VoiceCards for testing (Bakery, SaaS, Fashion)
```

---

## 🛠️ Getting Started

### 1. Prerequisites
Ensure you have Python 3.10+ installed. 

### 2. Install Dependencies
Install the required packages from the requirements file:
```bash
pip install -r requirements.txt
```

### 3. Environment Setup
The web scraper and AI builder rely on external APIs. Create a `.env` file in the root directory and add your API keys:
```bash
# .env
OPENAI_API_KEY=your_openai_api_key_here
SERPAPI_KEY=your_serpapi_key_here
```

### 4. Run the Application
Launch the interactive Streamlit dashboard:
```bash
streamlit run app.py
```
This will spin up a local web server (usually at `http://localhost:8501`). Enter a target URL in the sidebar, select your target geography and language, and click "Analyze Brand & Generate Content" to start the live pipeline.

---

## 🧠 How the Pipeline Works

1. **Input**: User provides a company URL (`sme_url`).
2. **Scraping (`voice_card/scraper.py`)**: The application runs an intelligent search utilizing SerpAPI to crawl the website's most valuable pages (Home, About, Blog). It uses an initial LLM pass to filter out low-value pages and keep high-signal text.
3. **Voice Building (`voice_card/builder.py`)**: The raw, scraped text is fed into GPT-4o, which extracts a highly structured `VoiceCard` containing tone sliders, pain points, personas, and vocabulary rules.
4. **Generation (`core/generator.py`)**: The newly built `VoiceCard` is passed into the `ContentGenerator`, which combines it with the GEO-SEO Master Prompt framework to write the final, localized marketing copy.
