import sys
import os
import json
from typing import Dict, Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

# Load secret environment variables from .env
load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

from core.generator import ContentGenerator
from voice_card import VoiceCard, Channel
from voice_card.scraper import scrape_brand
from voice_card.builder import build_voice_card
from image_generator import generate_brand_image

from core.spymaster import Spymaster
try:
    from engagement_model.predictor import EngagementPredictor
except Exception as e:
    print(f"Warning: Failed to load EngagementPredictor: {e}")
    EngagementPredictor = None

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

class GenerateImageRequest(BaseModel):
    brand_name: str
    industry: str
    visual_prompt: str
    aspect_ratio: str = "1:1"
    visual_profile: Optional[dict] = None  # Captured during VoiceCard phase

class SpymasterRequest(BaseModel):
    competitor_urls: list
    sme_url: str

class MonitoringRequest(BaseModel):
    url: str

class RemoveMonitoringRequest(BaseModel):
    url: str

BRAND_ASSETS_PATH = os.path.join(os.path.dirname(__file__), "brand_assets.json")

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
        context_path = os.path.join(os.path.dirname(__file__), "context.json")
        try:
            with open(context_path) as f:
                context_data = json.load(f)
        except Exception:
            context_data = {}
            print(f"⚠️ [WARNING] context.json not found at {context_path}, using defaults")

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

        # --- BRAND ASSETS INJECTION ---
        brand_assets_block = ""
        try:
            if os.path.exists(BRAND_ASSETS_PATH):
                with open(BRAND_ASSETS_PATH, "r") as f:
                    brand_assets = json.load(f)
                parts = []
                if brand_assets.get("tagline"):
                    parts.append(f"BRAND TAGLINE: {brand_assets['tagline']}")
                if brand_assets.get("mission"):
                    parts.append(f"BRAND MISSION: {brand_assets['mission']}")
                if brand_assets.get("tone_keywords"):
                    parts.append(f"TONE — USE these words/vibes: {', '.join(brand_assets['tone_keywords'])}")
                if brand_assets.get("avoid_keywords"):
                    parts.append(f"TONE — NEVER use these words: {', '.join(brand_assets['avoid_keywords'])}")
                if brand_assets.get("target_audience"):
                    parts.append(f"TARGET AUDIENCE: {brand_assets['target_audience']}")
                if brand_assets.get("example_copy"):
                    parts.append(f"EXAMPLE COPY (match this style): {brand_assets['example_copy'][:500]}")
                if brand_assets.get("colors"):
                    parts.append(f"BRAND COLORS: {', '.join(brand_assets['colors'])}")
                if parts:
                    brand_assets_block = "\n".join(parts)
                    print(f"🎨 [TRACE] Brand Kit loaded ({len(parts)} assets injected)")
        except Exception as e:
            print(f"⚠️ [WARNING] Could not load brand assets: {e}")

        base_task = (
            f"Produce elite, high-converting marketing copy for {vc.brand_name} ({url}). "
            f"INDUSTRY: {brand_industry}. "
            f"CORE VALUE PROPS: {brand_props}. "
            f"MARKETING ANGLE: {strategy}. "
            f"KEYWORDS TO WEAVE IN: {keywords}. "
            f"IMPORTANT: Strictly adhere to the brand's unique voice and avoid generic AI jargon unless it's a tech product."
        )

        if brand_assets_block:
            base_task += f"\n\n--- BRAND KIT GUIDELINES ---\n{brand_assets_block}"

        result_payload = {
            "brand": vc.dict(),
            "content": {},
            "voice_card_data": {
                "tagline": brand_props,
                "mission": f"Our mission at {vc.brand_name} is to dominate the {brand_industry} category.",
                "colors": vc.visual.primary_colors if (vc.visual and vc.visual.primary_colors) else ["#1A1A2E"],
                "fonts": vc.visual.font_primary if (vc.visual and vc.visual.font_primary) else "Inter",
                "tone_keywords": [t.axis.value for t in vc.tone.base if t.position >= 0.5] if vc.tone else [],
                "avoid_keywords": list(vc.vocabulary.never_terms) if vc.vocabulary else [],
                "target_audience": target_persona,
                "example_copy": vc.examples[0].content if vc.examples else "",
                "competitor_urls": [],
            }
        }

        # LinkedIn
        try:
            print(f"🚀 [TRACE] Stage 2a: LinkedIn...")
            linkedin_result = gen.generate(
                voice_card=vc, channel=Channel.LINKEDIN, persona_id=target_persona,
                task=f"{base_task} Create a high-impact LinkedIn post. Return a JSON structure with hook, body, and cta.", language="English"
            )
            result_payload["content"]["linkedin"] = sanitize_output(linkedin_result)
        except Exception as e:
            print(f"❌ [ERROR] LinkedIn Failed: {e}")

        # Instagram
        try:
            print(f"🚀 [TRACE] Stage 2b: Instagram...")
            instagram_result = gen.generate(
                voice_card=vc, channel=Channel.INSTAGRAM, persona_id=target_persona,
                task=f"{base_task} Create a short, punchy Instagram caption. Return a JSON structure with hook, body, and cta.", language="English"
            )
            result_payload["content"]["instagram"] = sanitize_output(instagram_result)
        except Exception as e:
            print(f"❌ [ERROR] Instagram Failed: {e}")

        # Website Copy (Hero, About, Features, CTA)
        try:
            print(f"🚀 [TRACE] Stage 2c: Website Copy...")
            website_task = (
                f"{base_task} "
                f"Generate GEO-optimized website copy for {vc.brand_name}. "
                f"Return a JSON object with these keys: "
                f'"hero_headline" (max 10 words, punchy), '
                f'"hero_subheadline" (max 25 words, benefit-driven), '
                f'"about_section" (134-167 words, answer-first citability pattern), '
                f'"features" (array of 3 objects with "title" and "description" keys), '
                f'"cta_text" (max 8 words, action-oriented), '
                f'"meta_title" (60 chars max), '
                f'"meta_description" (160 chars max). '
                f"IMPORTANT: All copy must follow the brand voice and GEO citability rules."
            )
            website_result = gen.generate(
                voice_card=vc, channel=Channel.LANDING_PAGE, persona_id=target_persona,
                task=website_task, language="English"
            )
            
            website_content = website_result.get("content", {})
            
            # Robust JSON extraction
            parsed_data = {}
            if isinstance(website_content, str):
                try:
                    import json, re
                    json_str = website_content
                    # Clean up markdown fences
                    if "```json" in json_str:
                        json_str = json_str.split("```json")[1].split("```")[0]
                    elif "```" in json_str:
                        json_str = json_str.split("```")[1].split("```")[0]
                    parsed_data = json.loads(json_str.strip())
                except Exception as e:
                    print(f"⚠️ [WARNING] Failed to parse website_content JSON string: {e}")
            elif isinstance(website_content, dict):
                parsed_data = website_content

            # Fallback: Check if the AI returned the layout directly in the root of website_result
            # (which happens when our new 'Schema-Aware' generator works correctly)
            if not parsed_data or "hero_headline" not in parsed_data:
                # Look for keys in the parent object
                potential_keys = ["hero_headline", "features", "about_section"]
                if any(k in website_result for k in potential_keys):
                    parsed_data = {k: website_result[k] for k in website_result if k in (potential_keys + ["meta_description", "cta_text", "hero_subheadline"])}

            # Final check: if we found some layout data, we use it. Otherwise, use the 'content' string as a fallback.
            if parsed_data and any(k in parsed_data for k in ["hero_headline", "headline", "about_section"]):
                result_payload["content"]["website"] = parsed_data
            else:
                result_payload["content"]["website"] = website_result

            print(f"✅ [TRACE] Website Copy complete (Keys found: {list(parsed_data.keys()) if parsed_data else 'None'})")

        except Exception as e:
            print(f"❌ [ERROR] Website Copy Failed: {e}")
            result_payload["content"]["website"] = None

        # Generate a visual prompt suggestion for the "Generate Visuals" button
        result_payload["visual_prompt_suggestion"] = (
            f"A professional marketing hero image for {vc.brand_name}, "
            f"a {brand_industry} company. Visual theme: {brand_props}. "
            f"Modern, clean, premium aesthetic."
        )

        # --- PREDICT ENGAGEMENT (LinkedIn & Instagram) ---
        for channel in ["linkedin", "instagram"]:
            content_obj = result_payload["content"].get(channel)
            if not content_obj: continue
            
            raw_text = content_obj.get("content", "")
            if not raw_text: continue
            
            engagement_data = {
                "tier": "unknown",
                "probabilities": {},
                "advice": "",
                "needs_review": True
            }
            
            if EngagementPredictor:
                try:
                    predictor = EngagementPredictor()
                    pred = predictor.predict(str(raw_text), verbose=False)
                    engagement_data["tier"] = pred["tier"]
                    engagement_data["probabilities"] = pred["probabilities"]
                    engagement_data["advice"] = pred.get("advice", "")
                    engagement_data["needs_review"] = pred["tier"] in ["low", "medium"]
                except Exception as e:
                    print(f"⚠️ [WARNING] Engagement prediction failed for {channel}: {e}")
            
            # Nest engagement data in the channel payload
            result_payload["content"][channel]["engagement"] = engagement_data

        # Keep legacy top-level keys for LinkedIn to avoid immediate frontend breakage 
        # while we migrate to the new nested structure.
        # SAFE ACCESS: Use .get() to avoid 500 errors if LinkedIn generation failed.
        content_map = result_payload.get("content", {})
        li_data = content_map.get("linkedin")
        
        if li_data and isinstance(li_data, dict):
            li_engagement = li_data.get("engagement", {})
            result_payload["engagement_tier"] = li_engagement.get("tier", "unknown")
            result_payload["engagement_probs"] = li_engagement.get("probabilities", {})
            result_payload["engagement_advice"] = li_engagement.get("advice", "")
            result_payload["needs_review"] = li_engagement.get("needs_review", True)
        else:
            print(f"⚠️ [WARNING] LinkedIn content missing from payload. Skipping legacy ROI update.")
            result_payload["engagement_tier"] = "unknown"
            result_payload["engagement_probs"] = {}
            result_payload["engagement_advice"] = "LinkedIn content generation failed or was skipped."
            result_payload["needs_review"] = True

        print(f"✅ [TRACE] Pipeline complete.")
        return result_payload

    except Exception as e:
        print(f"❌ [FATAL] Pipeline Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/generate-image")
def generate_image_endpoint(request: GenerateImageRequest):
    """On-demand image generation triggered by the 'Generate Visuals' button."""
    try:
        result = generate_brand_image(
            brand_name=request.brand_name,
            industry=request.industry,
            visual_prompt=request.visual_prompt,
            aspect_ratio=request.aspect_ratio,
            visual_profile=request.visual_profile,
        )
        return {
            "image_base64": result["image_base64"],
            "mime_type": result["mime_type"],
            "caption": result.get("caption"),
        }
    except Exception as e:
        print(f"❌ [ERROR] Image Generation Failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/spymaster")
def run_spymaster(request: SpymasterRequest):
    if not request.competitor_urls or not request.sme_url:
        raise HTTPException(status_code=400, detail="Missing URLs")
        
    try:
        # Build VoiceCard for SME
        scrape_result = scrape_brand(website_url=request.sme_url, verbose=False)
        vc = build_voice_card(
            brand_text=scrape_result.brand_text,
            domain=scrape_result.domain,
            past_posts=scrape_result.past_posts
        )
        persona_id = vc.personas[0].id if vc.personas else "default"
        
        # Init tools
        predictor = EngagementPredictor() if EngagementPredictor else None
        gen = ContentGenerator(provider="gemini")
        spy = Spymaster(gen, predictor)
        
        # Run
        spy_result = spy.analyze_competitors(
            competitor_urls=request.competitor_urls,
            voice_card=vc,
            persona_id=persona_id,
            language="English"
        )
        
        return spy_result
        
    except Exception as e:
        print(f"❌ [ERROR] Spymaster Failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# --- BRAND ASSETS ENDPOINTS ---

@app.get("/api/brand-assets")
def get_brand_assets():
    if not os.path.exists(BRAND_ASSETS_PATH):
        return {}
    with open(BRAND_ASSETS_PATH, "r") as f:
        return json.load(f)

@app.post("/api/brand-assets")
def save_brand_assets(assets: dict):
    with open(BRAND_ASSETS_PATH, "w") as f:
        json.dump(assets, f, indent=2)
    return {"status": "ok"}

# --- MONITORING & HISTORY ENDPOINTS ---

MONITORED_SITES_PATH = os.path.join(os.path.dirname(__file__), "monitored_sites.json")
HISTORY_DIR = os.path.join(os.path.dirname(__file__), "history")

@app.get("/api/monitoring")
def list_monitored_sites():
    if not os.path.exists(MONITORED_SITES_PATH):
        return []
    with open(MONITORED_SITES_PATH, "r") as f:
        return json.load(f)

@app.post("/api/monitoring/add")
def add_monitored_site(request: MonitoringRequest):
    url = request.url
    if not url:
        raise HTTPException(status_code=400, detail="URL is required")
    
    sites = []
    if os.path.exists(MONITORED_SITES_PATH):
        with open(MONITORED_SITES_PATH, "r") as f:
            sites = json.load(f)
    
    if url not in sites:
        sites.append(url)
        with open(MONITORED_SITES_PATH, "w") as f:
            json.dump(sites, f, indent=2)
    
    return {"status": "ok", "sites": sites}

@app.post("/api/monitoring/remove")
def remove_monitored_site(request: RemoveMonitoringRequest):
    url = request.url
    if not os.path.exists(MONITORED_SITES_PATH):
        return {"status": "ok", "message": "List already empty"}
    
    with open(MONITORED_SITES_PATH, "r") as f:
        sites = json.load(f)
    
    if url in sites:
        sites.remove(url)
        with open(MONITORED_SITES_PATH, "w") as f:
            json.dump(sites, f, indent=2)
            
    return {"status": "ok", "sites": sites}

@app.get("/api/history")
def list_history():
    if not os.path.exists(HISTORY_DIR):
        return []
    
    files = []
    for f in os.listdir(HISTORY_DIR):
        if f.endswith(".json"):
            files.append(f)
    
    # Sort by timestamp (in filename) descending
    files.sort(reverse=True)
    return files

@app.get("/api/history/{filename}")
def get_history_detail(filename: str):
    file_path = os.path.join(HISTORY_DIR, filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="History file not found")
    
    with open(file_path, "r") as f:
        return json.load(f)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
