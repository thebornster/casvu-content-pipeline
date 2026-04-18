from content_engine import scout, ear, brain, strategist

def run_pipeline():
    print("--- 🚀 Starting Daily Content Pipeline ---")
    
    # 1. Scout for queries
    queries = scout.generate_search_queries() 
    
    # 2. Harvest raw news
    news = ear.harvest_news(queries)
    
    # 3. Brain selects the winner
    winner = brain.run_brain(news) 
    
    if winner:
        # 4. Strategist creates the brief
        strategist.run_strategist(winner)
        print("--- ✅ Pipeline Complete: Context JSON Ready ---")
    else:
        print("--- 🛑 Pipeline Halted: No quality trends today ---")

if __name__ == "__main__":
    run_pipeline()