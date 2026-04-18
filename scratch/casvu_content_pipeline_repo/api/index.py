import sys
import os
import json
from typing import Dict
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

# Load secret environment variables from .env
load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

from generator import ContentGenerator
from voice_card import VoiceCard, Channel
from scraper import scrape_brand
from builder import build_voice_card

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class GenerateRequest(BaseModel):
    url: str

def sanitize_output(data: Dict) -> Dict:
    """Ensure hashtags is a list and structure is clean."""
    if not isinstance(data, dict):
        return {"content": str(data), "hashtags": []}
    
    # Extract hashtags
    hashtags = data.get("hashtags", [])
    if isinstance(hashtags, str):
        import re
        hashtags = re.split(r"[\s,]+", hashtags)
    elif not isinstance(hashtags, list):
        hashtags = []
    
    # Clean up hashtags (remove empty, strip #)
    hashtags = [t.strip().replace("#", "") for t in hashtags if t and isinstance(t, str)]
    data["hashtags"] = hashtags
    return data

@app.middleware("http")
async def log_requests(request, call_next):
    print(f"DEBUG: Incoming {request.method} {request.url.path}")
    response = await call_next(request)
    print(f"DEBUG: Response {response.status_code} for {request.url.path}")
    return response

@app.get("/api/debug/ping")
async def ping():
    return {"status": "pong", "message": "Backend is reachable through proxy!"}

@app.get("/api/health")
async def health():
    return {"status": "ok"}

@app.post("/api/generate")
def generate_content(request: GenerateRequest):
    url = request.url
    if not url:
        raise HTTPException(status_code=400, detail="URL is required")

    print(f"🚀 [TRACE] STAGE 1: Starting Active Research for {url}")

    try:
        # 1. SCRAPE
        print(f"🚀 [TRACE] Stage 1a: Scraping web signal via SerpAPI...")
        try:
            scrape_result = scrape_brand(website_url=url, verbose=True)
            print(f"✅ [TRACE] Stage 1a Complete: {scrape_result.pages_kept} pages analyzed")
        except Exception as e:
            print(f"❌ [ERROR] Scraper Failed: {e}")
            raise HTTPException(status_code=500, detail=f"Research failed: {str(e)}")

        # 2. BUILD VOICE CARD
        print(f"🚀 [TRACE] Stage 1b: Building Brand Voice Card...")
        try:
            vc = build_voice_card(
                brand_text=scrape_result.brand_text,
                domain=scrape_result.domain,
                past_posts=scrape_result.past_posts
            )
            print(f"✅ [TRACE] Stage 1b Complete: Brand '{vc.brand_name}' identified")
        except Exception as e:
            print(f"❌ [ERROR] Builder Failed: {e}")
            raise HTTPException(status_code=500, detail=f"Strategy building failed: {str(e)}")

        # 3. GENERATE (Using context.json for strategy/keywords)
        print(f"🚀 [TRACE] STAGE 2: Generating Content Suite")
        context_path = "/Users/beast/Downloads/context.json"
        try:
            with open(context_path) as f:
                context_data = json.load(f)
        except Exception:
            context_data = {}
            print("⚠️ [WARNING] context.json not found, using defaults")

        gen = ContentGenerator(provider="gemini")
        
        # Pick first persona
        target_persona = vc.personas[0].id if vc.personas else None
        if not target_persona:
            raise HTTPException(status_code=500, detail="No personas generated for brand")

        # --- DYNAMIC STRATEGY COMPOSITION ---
        # Instead of forcing static AI context, we derive the core angle from the research (VoiceCard).
        brand_industry = vc.industry or "General Business"
        brand_props = ", ".join(vc.value_props[:3]) if vc.value_props else "Quality and Service"
        
        # Extract keywords from context.json if available, but filter out 'AI bias' for non-AI brands
        context_keywords = context_data.get("seo", {}).get("keywords", [])
        context_strategy = context_data.get("engagement_strategy", {}).get("primary_angle", "")
        
        # Heuristic: Is this actually an AI/Tech brand?
        tech_indicators = ["ai", "software", "tech", "saas", "digital", "automation"]
        is_tech_brand = any(ind in brand_industry.lower() or ind in brand_props.lower() for ind in tech_indicators)
        
        if not is_tech_brand:
            # For non-tech brands, we strip the AI-heavy context and use brand-specific strategy
            keywords = brand_props
            strategy = f"Highlight the traditional craftsmanship, quality, and heritage of {vc.brand_name} in {brand_industry}."
            print(f"🌲 [TRACE] Non-tech brand detected. Using organic strategy: {brand_industry}")
        else:
            # For tech brands, keep the advanced AI strategies if they exist
            keywords = ", ".join(context_keywords) if context_keywords else brand_props
            strategy = context_strategy or f"Position {vc.brand_name} as a cutting-edge leader in {brand_industry}."
            print(f"🚀 [TRACE] Tech brand detected. Using advanced strategy logic.")

        base_task = (
            f"Produce elite, high-converting marketing copy for {vc.brand_name} ({url}). "
            f"INDUSTRY: {brand_industry}. "
            f"CORE VALUE PROPS: {brand_props}. "
            f"MARKETING ANGLE: {strategy}. "
            f"KEYWORDS TO WEAVE IN: {keywords}. "
            f"IMPORTANT: Strictly adhere to the brand's unique voice and avoid generic AI jargon unless it's a tech product."
        )

        result_payload = {
            "brand": vc.dict(),
            "content": {}
        }

        # LinkedIn
        try:
            print(f"🚀 [TRACE] Stage 2a: LinkedIn...")
            linkedin_result = gen.generate(
                voice_card=vc, channel=Channel.LINKEDIN, persona_id=target_persona,
                task=f"{base_task} Create a high-impact LinkedIn post.", language="English"
            )
            result_payload["content"]["linkedin"] = sanitize_output(linkedin_result)
        except Exception as e:
            print(f"❌ [ERROR] LinkedIn Failed: {e}")

        # Instagram
        try:
            print(f"🚀 [TRACE] Stage 2b: Instagram...")
            instagram_result = gen.generate(
                voice_card=vc, channel=Channel.INSTAGRAM, persona_id=target_persona,
                task=f"{base_task} Create a short, punchy Instagram caption.", language="English"
            )
            result_payload["content"]["instagram"] = sanitize_output(instagram_result)
        except Exception as e:
            print(f"❌ [ERROR] Instagram Failed: {e}")

        print(f"✅ [TRACE] Pipeline complete.")
        return result_payload

    except Exception as e:
        print(f"❌ [FATAL] Pipeline Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
