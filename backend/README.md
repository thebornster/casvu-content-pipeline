# CASVU Backend: AI Logic & Pipelines

This directory contains the core "intelligence" of the CASVU AGENT. It is a FastAPI-powered engine that integrates competitive intelligence, brand voice modeling, and machine learning.

## 📁 Directory Breakdown

- **`/core`**: High-level orchestrators.
  - `generator.py`: The content production engine using the Phase 1 Master Prompt.
  - `spymaster.py`: The competitive arbitrage and research orchestrator.
- **`/voice_card`**: Brand DNA management.
  - `scraper.py`: Real-time web signal extraction.
  - `builder.py`: Logic to convert signals into structured VoiceCards.
- **`/engagement_model`**: ML-driven prediction.
  - `predictor.py`: Injects engagement probability tiers and optimization advice.
- **`/content_engine`**: Automation services for trend discovery and multi-channel synchronization.

## 🛠️ Tech Stack
- **FastAPI**: Asynchronous high-performance routing.
- **LightGBM**: Gradient boosting for engagement scoring.
- **Exa AI & SerpAPI**: Real-time web search and citable signal extraction.
- **Google GenAI / OpenAI**: Advanced LLM reasoning agents.

## ⚙️ Development
To run the backend independently:
```bash
python index.py
```
Default port: `8001`
Docs: `http://localhost:8001/docs`

## 🔗 Syncing with Upstream
The logic in `core/` and `voice_card/` is synced with the [casvu-content-pipeline](https://github.com/thebornster/casvu-content-pipeline). When pulling updates from upstream, ensure `index.py` (the local API gateway) remains compatible with any changes to the class signatures.
