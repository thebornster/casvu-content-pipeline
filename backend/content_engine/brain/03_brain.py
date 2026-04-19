import json
import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

def load_json(path):
    with open(path, 'r') as f:
        return json.load(f)

def run_brain():
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    
    # 1. Load our data
    voice = load_json("assets/company_voice.json")
    harvest = load_json("assets/raw_harvest.json")
    
    if not harvest:
        print("Brain Error: No news to process.")
        return

    # 2. Prepare the analysis prompt
    # We ask the LLM to act as a judge
    prompt = f"""
    You are the Strategic Brain for {voice['brand_name']}. 
    Your task is to analyze the following list of news articles and pick the ONE that best fits the brand's voice and strategic goals.

    Brand Core Values: {voice['value_props']}
    Target Persona Pain: {voice['personas'][0]['core_pain']}

    Articles to analyze:
    {json.dumps(harvest, indent=2)}

    Evaluation Criteria (Score 1-10):
    1. Authority: Can Linear speak on this as a leader in high-velocity product ops?
    2. Contrarian Potential: Can we push back against manual, slow processes here?
    3. Audience Value: Is this useful for a Product Manager?

    Output ONLY a JSON object: