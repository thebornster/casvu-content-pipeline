# Voice Card

## Overview
The Voice Card module is responsible for defining and extracting the brand's personality and tone. It provides the foundational structures and data used throughout the content generation pipeline.

## Directory Structure
- `voice_card.py`: Defines controlled vocabularies, enums, and the `VoiceCard` structure.
- `builder.py`: Processes raw brand text into a structured `VoiceCard`.

## Usage
1. Use `builder.py` to generate a `VoiceCard` from raw brand text.
2. Import the `VoiceCard` structure in other modules as needed.

## Dependencies
- Python 3.8+
- OpenAI API

## Environment Variables
Ensure the following environment variables are set in your `.env` file:
- `OPENAI_API_KEY`