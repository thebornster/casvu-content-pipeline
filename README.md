# CASVU AGENT: Autonomous Marketing & SEO Intelligence

![CASVU Banner](https://images.unsplash.com/photo-1460925895917-afdab827c52f?auto=format&fit=crop&q=80&w=2426&ixlib=rb-4.0.3)

CASVU AGENT is a high-performance, autonomous marketing pipeline designed for SMEs. It transforms a single URL into a complete performance marketing suite using competitive arbitrage, GEO-SEO mastery, and ML-driven engagement prediction.

## 🚀 Key Features

- **Spymaster Competitive Arbitrage**: Automatically scrapes and analyzes competitors to generate "counter-programmed" content that out-positions the market.
- **Engagement Predictor**: A LightGBM-based ML model that scores content quality and ROI probability before you publish.
- **Autonomous Brand Kit**: Instantly extracts Brand DNA (tone, voice, colors, value props) from any URL to ensure 100% brand alignment.
- **GEO-SEO Content Engine**: Generates website and social copy optimized for local search and AI citability.
- **Virtual Asset Pipeline**: One-click generation of brand-aligned marketing visuals contextually aware of the post content.

## 🏗️ Architecture

The project is organized as a clean Monorepo:

### ⚛️ Frontend (`/src`)
- **Framework**: React + Vite + Tailwind CSS
- **Design System**: Liquid Glass (Custom Glassmorphism)
- **State Management**: React Hooks + Framer Motion for micro-animations.

### 🐍 Backend (`/backend`)
- **Framework**: FastAPI (Python 3.10+)
- **AI Integration**: Gemini 1.5 Pro / GPT-4o
- **ML Engine**: LightGBM + Scikit-Learn (Engagement Prediction)
- **Scraping**: Exa AI + SerpAPI for real-time competitive signal.

## 🛠️ Quick Start

### 1. Prerequisites
- Node.js 18+
- Python 3.10+
- [Homebrew](https://brew.sh/) (for macOS dependencies)

### 2. Environment Setup
Create a `.env` in the root:
```env
OPENAI_API_KEY=your_key
GEMINI_API_KEY=your_key
EXA_API_KEY=your_key
SERPAPI_KEY=your_key
```

### 3. Launch Backend
```bash
cd backend
brew install libomp  # Required for LightGBM on macOS
pip install -r requirements.txt
python index.py
```

### 4. Launch Frontend
```bash
npm install
npm run dev
```

## 🔗 Internal Integration
This agent utilizes the core orchestrators and voice-card logic from the [casvu-content-pipeline](https://github.com/thebornster/casvu-content-pipeline), adapted for real-time SaaS delivery and interactive UI control.

---
Built with pride for the Casvu SME Ecosystem.
