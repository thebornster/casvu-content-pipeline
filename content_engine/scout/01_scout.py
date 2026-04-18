import json
import os
from openai import OpenAI # Or anthropic, etc.

# Load your Brand Voice JSON
def load_brand_voice(path="assets/company_voice.json"):
    with open(path, 'r') as f:
        return json.load(f)

def generate_search_queries(brand_voice):
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    
    # We feed the LLM specific parts of the JSON to save tokens and focus its "brain"
    brand_context = {
        "industry": brand_voice["industry"],
        "value_props": brand_voice["value_props"],
        "target_persona": brand_voice["personas"][0]["core_pain"],
        "off_limit_terms": [e["term"] for e in brand_voice["vocabulary"]["entries"] if e["rule"] == "never"]
    }

    prompt = f"""
    You are a Search Intelligence Agent for {brand_voice['brand_name']}.
    Your goal is to generate 5 precise search queries to find news/trends from the last 48 hours.
    
    Brand Context:
    - Industry: {brand_context['industry']}
    - Value Props: {brand_context['value_props']}
    - Customer Pain: {brand_context['target_persona']}
    
    Guidelines:
    1. Find news where the brand can offer a "Direct/Bold" opinion (Linear's tone).
    2. Focus on: AI in product ops, high-velocity engineering, and the death of manual project management.
    3. Avoid "hype" news. Look for technical shifts or workflow bottlenecks.
    4. Use search operators like 'after:2026-04-16' to ensure recency.

    Output ONLY a valid JSON list of 5 strings.
    """

    response = client.chat.completions.create(
        model="gpt-4o", # or "claude-3-5-sonnet-20240620"