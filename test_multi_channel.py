import json
import os
from generator import ContentGenerator
from voice_card import VoiceCard, Channel

def run_multi_channel_test():
    gen = ContentGenerator(provider="gemini")
    
    # Load the Fashion Mock Brand
    with open("mock_brands/fashion.json") as f:
        data = json.load(f)
        vc = VoiceCard(**data)
    
    print(f"🚀 Testing Instagram Channel for {vc.brand_name}...\n")
    
    result = gen.generate(
        voice_card=vc,
        channel=Channel.INSTAGRAM,
        persona_id="gen-z",
        task="Write a storytelling post about our newest organic cotton collection. Focus on the circular economy.",
        language="English"
    )
    
    print("--- INSTAGRAM OUTPUT ---")
    print(f"CONTENT:\n{result.get('content')}")
    print(f"\nCITABILITY SCORE: {result.get('citability_score')}/100")
    print(f"TRANS_NOTES: {result.get('transcreation_notes')}")

if __name__ == "__main__":
    run_multi_channel_test()
