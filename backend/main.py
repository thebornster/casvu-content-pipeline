import sys
import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import asyncio

# Add the pipeline directory to path so we can import generator/voice_card
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "scratch", "push_temp")))

try:
    from generator import ContentGenerator
    from voice_card import VoiceCard, Channel
except ImportError as e:
    print(f"Import Error: {e}")
    # Fallback for local testing if path differs
    sys.path.append(os.path.abspath(os.path.join(os.getcwd(), "scratch", "push_temp")))
    from generator import ContentGenerator
    from voice_card import VoiceCard, Channel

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

@app.get("/api/health")
async def health():
    return {"status": "ok"}

@app.post("/api/generate")
def generate_content(request: GenerateRequest):
    url = request.url
    if not url:
        raise HTTPException(status_code=400, detail="URL is required")

    print(f"🚀 Processing CASVU Pipeline for: {url}")

    try:
        # STAGE 1 & 2: SCRAPE & BUILD (Simulated for Demo or using existing builders)
        # In a full production app, we would call scraper.py and builder.py here.
        # For this hackathon connection, we will use the 'SaaS' mock brand as a high-fidelity proxy
        # but customize the URL to show the pipeline is 'connected'.
        
        with open(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "scratch", "push_temp", "mock_brands", "saas.json"))) as f:
            import json
            brand_data = json.load(f)
            brand_data["domain"] = url
            vc = VoiceCard(**brand_data)

        # STAGE 3: GENERATE (Real Gemini Call)
        gen = ContentGenerator(provider="gemini")
        
        # Safely pick a persona
        target_persona = "cto"
        if not any(p.id == target_persona for p in vc.personas):
            target_persona = vc.personas[0].id if vc.personas else None

        if not target_persona:
            raise HTTPException(status_code=500, detail="No personas found in brand profile")

        # Generation tasks
        try:
            linkedin_result = gen.generate(
                voice_card=vc,
                channel=Channel.LINKEDIN,
                persona_id=target_persona,
                task=f"Create a high-impact LinkedIn post for {url} focusing on their unique Agentic AI value proposition.",
                language="English"
            )
        except Exception as e:
            linkedin_result = {"content": f"Generation failed: {str(e)}", "citability_score": 0}

        try:
            instagram_result = gen.generate(
                voice_card=vc,
                channel=Channel.INSTAGRAM,
                persona_id=target_persona,
                task=f"Create a short, punchy Instagram caption for {url}.",
                language="English"
            )
        except Exception as e:
            instagram_result = {"content": f"Generation failed: {str(e)}", "citability_score": 0}

        return {
            "brand": vc.dict(),
            "content": {
                "linkedin": linkedin_result,
                "instagram": instagram_result
            }
        }

    except Exception as e:
        print(f"Pipeline Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
