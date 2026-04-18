import os
import json
from exa_py import Exa
from datetime import datetime, timedelta
from dotenv import load_dotenv

load_dotenv()

# Initialize Exa client
# Ensure your .env has EXA_API_KEY
exa = Exa(api_key=os.environ["EXA_API_KEY"])

def harvest_news(queries):
    # Calculate a fresh date (last 3 days)
    yesterday = (datetime.now() - timedelta(days=3)).strftime("%Y-%m-%d")
    
    all_results = []
    
    for query in queries:
        print(f"Searching for: {query}...")
        try:
            # Updated for 2026 SDK: 
            # 1. Removed 'use_autoprompt' (now default/deprecated)
            # 2. 'text' is now a dictionary option inside 'contents'
            search_response = exa.search_and_contents(
                query,
                type="neural",
                num_results=3,
                start_published_date=yesterday,
                text={"max_characters": 2000} 
            )
            
            for result in search_response.results:
                all_results.append({
                    "title": result.title,
                    "url": result.url,
                    "published_date": result.published_date,
                    "text": result.text # Already capped by max_characters above
                })
        except Exception as e: