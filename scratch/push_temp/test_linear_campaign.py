import json
import os
from generator import ContentGenerator
from voice_card import VoiceCard, Channel, FunnelStage

def run_linear_context_test():
    # 1. Load Linear Brand DNA
    try:
        with open("/Users/beast/Downloads/company_voice.json") as f:
            voice_data = json.load(f)
            # Fix potential enum issues in raw JSON if any
            vc = VoiceCard(**voice_data)
    except Exception as e:
        print(f"Error reading company_voice.json: {e}")
        return

    # 2. Load Strategic Context
    try:
        with open("/Users/beast/Downloads/context.json") as f:
            context = json.load(f)
    except Exception as e:
        print(f"Error reading context.json: {e}")
        return

    # 3. Create the Merged Task
    strategy = context.get("engagement_strategy", {}).get("primary_angle")
    seo_keywords = ", ".join(context.get("seo", {}).get("keywords", []))
    hashtags = " ".join(context.get("seo", {}).get("hashtags", []))
    
    # Force the engine to bridge Linear's DNA with these specific tactics
    merged_task = f"""
    STRATEGIC ANGLE: {strategy}
    SEO INJECTION: {seo_keywords}
    
    TASK: Write a 'Self-Driving' product ops post for LinkedIn. 
    Target a high-sophistication Product Manager. 
    Focus on moving from 'Mundane Tasks' to 'Strategic Orchestration'.
    Use Linear's reserved but bold tone.
    """

    print(f"🚀 Integrating Linear DNA with Campaign Context...\n")
    
    # 4. Generate
    try:
        gen = ContentGenerator(provider="gemini")
        result = gen.generate(
            voice_card=vc,
            channel=Channel.LINKEDIN,
            persona_id="product-manager",
            task=merged_task,
            language="English"
        )
        
        print(f"--- LINEAR + AGENTIC CONTEXT OUTPUT ---")
        print(f"CONTENT:\n{result.get('content')}")
        print(f"\nHASHTAGS: {hashtags}")
        print(f"\nCITABILITY SCORE: {result.get('citability_score')}/100")
        
    except Exception as e:
        print(f"Generation Error: {e}")

if __name__ == "__main__":
    run_linear_context_test()
