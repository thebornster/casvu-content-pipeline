import json
import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

def load_json(path):
    with open(path, 'r') as f:
        return json.load(f)

def run_strategist():
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    
    # Load inputs
    voice = load_json("assets/company_voice.json")
    winner = load_json("assets/winning_topic.json")
    
    prompt = f"""
    You are the Senior Content Strategist for {voice['brand_name']}. 
    Your goal is to create a high-engagement "Context JSON" based on a winning news item.

    Brand Tone: {voice['tone']}
    Value Props: {voice['value_props']}

    The Winning News:
    Title: {winner['title']}
    Full Text: {winner['text']}

    Task:
    1. Select a Copywriting Framework (PAS, AIDA, or BAB).
    2. Generate 3 "Stop-the-Scroll" Hooks using Linear's direct/reserved style.
    3. Define a Visual Direction that avoids stock photos (Linear's policy).

    Output ONLY a JSON object:
    {{
      "engagement_strategy": {{
        "primary_angle": "string",
        "copywriting_framework": "string",
        "suggested_hooks": ["string", "string", "string"]