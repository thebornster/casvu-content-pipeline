import json
import os
from generator import ContentGenerator
from voice_card import VoiceCard, Channel

def run_context_test():
    # 1. Load Custom Context
    try:
        with open("/Users/beast/Downloads/context.json") as f:
            context = json.load(f)
    except Exception as e:
        print(f"Error reading context.json: {e}")
        return

    # 2. Setup a Base VoiceCard (AI Tech Brand from our mock data)
    try:
        with open("mock_brands/saas.json") as f:
            data = json.load(f)
            vc = VoiceCard(**data)
    except Exception as e:
        print(f"Error reading saas.json: {e}")
        return

    # 3. Extract Tactical Intelligence
    strategy = context.get("engagement_strategy", {}).get("primary_angle", "AI-driven agility")
    keywords = ", ".join(context.get("seo", {}).get("keywords", []))
    hashtags = " ".join(context.get("seo", {}).get("hashtags", []))
    
    # Construct the ELITE Task
    task = f"""
    CAMPAIGN ANGLE: {strategy}
    SEO TARGETS: {keywords}
    
    CORE GOAL: Generate a high-velocity LinkedIn post that positions the user 
    as an 'AI Product Owner' who dominates roadmap chaos with agentic workflows.
    Use the career-boost angle. Be bold and futuristic.
    """

    print("🚀 Running Context Injection Test (Gemini 2.0)...\n")
    
    # 4. Generate
    try:
        gen = ContentGenerator(provider="gemini")
        result = gen.generate(
            voice_card=vc,
            channel=Channel.LINKEDIN,
            persona_id="cto", # Targeting the high-level persona in our SaaS card
            task=task,
            language="English"
        )
        
        print("--- CONTEXT-INFUSED LinkedIn Post ---")
        print(f"CONTENT:\n{result.get('content')}")
        print(f"\nHASHTAGS: {hashtags}")
        print(f"\nCITABILITY SCORE: {result.get('citability_score')}/100")
        print("-" * 40)
        
    except Exception as e:
        print(f"Generation Error: {e}")

if __name__ == "__main__":
    run_context_test()
