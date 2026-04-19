# Content Engine

## Overview
The Content Engine is responsible for generating brand-specific content by leveraging the following pipeline:

1. **Scout**: Generates search queries based on the brand voice.
2. **Ear**: Harvests news articles using the generated queries.
3. **Brain**: Analyzes harvested news to select the most relevant content.
4. **Strategist**: Develops engagement strategies for the selected content.

## Directory Structure
- `scout/`: Contains the `01_scout.py` script for generating search queries.
- `ear/`: Contains the `02_ear.py` script for harvesting news.
- `brain/`: Contains the `03_brain.py` script for analyzing news.
- `strategist/`: Contains the `04_strategist.py` script for developing strategies.
- `main.py`: Orchestrates the entire content engine workflow.

## Usage
1. Ensure all dependencies are installed.
2. Run `main.py` to execute the content engine pipeline.

## Dependencies
- Python 3.8+
- OpenAI API
- Exa API

## Environment Variables
Ensure the following environment variables are set in your `.env` file:
- `OPENAI_API_KEY`
- `EXA_API_KEY`