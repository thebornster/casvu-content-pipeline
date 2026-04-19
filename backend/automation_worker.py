"""
CASVU Automation Worker — Background Content Scheduler

Periodically scans monolithic-monitored sites, generates high-citability 
content and website copy, and archives the results in history/.
"""
import os
import json
import time
import uuid
from datetime import datetime
from typing import List, Dict

# Local imports from consolidated api directory
from scraper import scrape_brand
from builder import build_voice_card
from generator import ContentGenerator
from voice_card import Channel

HISTORY_DIR = os.path.join(os.path.dirname(__file__), "history")
MONITORED_SITES_PATH = os.path.join(os.path.dirname(__file__), "monitored_sites.json")

def process_site(url: str) -> Dict:
    """Runs the full CASVU pipeline for a single URL and returns the payload."""
    print(f"🔄 [WORKER] Processing: {url}")
    
    # 1. Scrape
    scrape_result = scrape_brand(website_url=url)
    
    # 2. Build Strategy
    vc = build_voice_card(
        brand_text=scrape_result.brand_text,
        domain=scrape_result.domain,
        past_posts=scrape_result.past_posts
    )
    
    # 3. Generate Content
    gen = ContentGenerator(provider="gemini")
    target_persona = vc.personas[0].id if vc.personas else "default"
    
    base_task = f"Produce elite marketing copy for {vc.brand_name} ({url})."
    
    # We generate a core set of assets for the history log
    payload = {
        "timestamp": datetime.now().isoformat(),
        "brand_name": vc.brand_name,
        "url": url,
        "content": {}
    }
    
    # LinkedIn
    payload["content"]["linkedin"] = gen.generate(
        voice_card=vc, channel=Channel.LINKEDIN, persona_id=target_persona,
        task=f"{base_task} Create a high-impact LinkedIn post.", language="English"
    )
    
    # Website Copy
    website_task = f"{base_task} Generate Hero and About sections optimized for GEO citability."
    payload["content"]["website"] = gen.generate(
        voice_card=vc, channel=Channel.LANDING_PAGE, persona_id=target_persona,
        task=website_task, language="English"
    )
    
    # Image Prompt (User said don't store images, so we store the prompt for on-demand gen)
    payload["visual_prompt"] = f"A professional marketing visual for {vc.brand_name}. Style: Modern, clean."
    
    return payload

def run_daily_cycle():
    """Loops through all monitored sites and runs the pipeline."""
    if not os.path.exists(MONITORED_SITES_PATH):
        print("⚠️ [WORKER] no monitored_sites.json found.")
        return

    with open(MONITORED_SITES_PATH, "r") as f:
        sites = json.load(f)

    if not sites:
        print("ℹ️ [WORKER] Monitoring list is empty.")
        return

    for site_url in sites:
        try:
            result = process_site(site_url)
            
            # Save to history
            domain_safe = site_url.replace("https://", "").replace("http://", "").replace("/", "_")
            filename = f"{domain_safe}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            save_path = os.path.join(HISTORY_DIR, filename)
            
            with open(save_path, "w") as f:
                json.dump(result, f, indent=2)
            
            print(f"✅ [WORKER] Saved history for {site_url} to {filename}")
        except Exception as e:
            print(f"❌ [WORKER] Failed to process {site_url}: {e}")

def main():
    """Simple infinite loop or single-pass test."""
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--test", action="store_true", help="Run a single pass and exit")
    parser.add_argument("--url", type=str, help="Process a specific URL immediately")
    args = parser.parse_args()

    if args.url:
        result = process_site(args.url)
        print(json.dumps(result, indent=2))
        return

    if args.test:
        run_daily_cycle()
        return

    # Background service logic
    print("🚀 [WORKER] CASVU Automation Active. Running every 24 hours.")
    while True:
        run_daily_cycle()
        print("💤 [WORKER] Cycle complete. Sleeping for 24 hours...")
        time.sleep(86400)

if __name__ == "__main__":
    main()
