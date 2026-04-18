# CASVU Content Generation Pipeline

## 🚀 Getting Started

### 1. Install Dependencies
```bash
pip install streamlit pydantic openai google-cloud-aiplatform
```

### 2. Set API Keys
```bash
export OPENAI_API_KEY='your_openai_key'
```

## 🧪 Testing the Generation

### Option A: CLI Test (Fastest)
Run the automated test script to see the **GEO-SEO citability** logic in action:
```bash
python test_generator.py
```

### Option B: Streamlit Dashboard (Visual)
Launch the interactive demo:
```bash
streamlit run app.py
```

## 📂 Repository Structure
- `generator.py`: The core "Master Prompt" engine.
- `app.py`: Integrated Streamlit UI for demos.
- `voice_card.py`: Pydantic models for brand profiles.
- `mock_brands/`: JSON samples for testing (Bakery, SaaS, Fashion).
- `test_generator.py`: Quick verification script.
