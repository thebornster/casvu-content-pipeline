import os
import json
from typing import List, Optional, Dict
from openai import OpenAI
try:
    import vertexai
    from vertexai.generative_models import GenerativeModel
    HAS_VERTEX = True
except ImportError:
    HAS_VERTEX = False

try:
    from google import genai
    HAS_GEMINI = True
except ImportError:
    HAS_GEMINI = False

import sys
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from voice_card import VoiceCard, Channel, Persona, AwarenessLevel, ContentIntent, FunnelStage

class ContentGenerator:
    """
    CASVU Content Generator — The "Brain" of the pipeline.
    Implements GEO-SEO Master Prompt logic, Citability Rules, and Brand Voice Alignment.
    """

    def __init__(self, provider: str = "openai", model: str = None):
        self.provider = provider
        if provider == "openai":
            self.client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))
            self.model = model or "gpt-4o"
        elif provider == "gemini":
            if not HAS_GEMINI:
                raise ImportError("google-genai not installed. Run: pip install google-genai")
            api_key = os.environ.get("GEMINI_API_KEY")
            if not api_key:
                raise ValueError("GEMINI_API_KEY not found in environment.")
            self.gemini_client = genai.Client(api_key=api_key)
            self.model_name = model or "gemini-2.5-flash"
        elif provider == "vertex":
            if not HAS_VERTEX:
                raise ImportError("vertexai not installed.")
            self.model_name = model or "gemini-1.5-pro-001"
        else:
            raise ValueError(f"Unknown provider: {provider}")

    def generate(self, 
                 voice_card: VoiceCard, 
                 channel: Channel, 
                 persona_id: str, 
                 task: str, 
                 language: str = "English",
                 context_brief: Optional[Dict] = None) -> Dict:
        """
        Generates content for a specific channel and persona using the Master Prompt logic.
        """
        # 1. Build the Advanced System Prompt (The "Master Prompt")
        system_prompt = self._build_master_system_prompt(voice_card, channel, persona_id, language)
        
        # 2. Build the User Prompt
        user_prompt = f"TASK: {task}\n\nDeliver the content in {language}. If the language is not English, also provide a short English summary of the approach used."
        
        if context_brief:
            user_prompt += f"\n\n--- CONTENT BRIEF CONTEXT ---\n{json.dumps(context_brief, indent=2)}\n\nUse the strategic context above to inform the content angle, framework, and keywords."

        # 3. Call LLM
        if self.provider == "openai":
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                response_format={"type": "json_object"}
            )
            raw_output = response.choices[0].message.content
        elif self.provider == "gemini":
            full_prompt = f"SYSTEM: {system_prompt}\n\nUSER: {user_prompt}\n\nReturn JSON ONLY."
            response = self.gemini_client.models.generate_content(
                model=self.model_name,
                contents=full_prompt,
            )
            raw_output = response.text
        else:
            # Vertex AI logic
            model = GenerativeModel(self.model_name)
            full_prompt = f"{system_prompt}\n\n{user_prompt}\n\nReturn JSON ONLY."
            response = model.generate_content(full_prompt)
            raw_output = response.text

        return self._parse_output(raw_output)

    def _build_master_system_prompt(self, vc: VoiceCard, channel: Channel, persona_id: str, language: str) -> str:
        """
        Combines the VoiceCard logic with the Phase 1 GEO-SEO Master Prompt rules.
        """
        persona = vc.get_persona(persona_id)
        recipe = vc.get_recipe(channel, persona_id)
        
        # Core Citability Rules (Phase 1)
        citability_rules = """
CORE CITABILITY RULES (GEO-SEO):
1. THE 134-167 WORD RULE: For 'About' or informational passages, aim for 134-167 words. This is the 'citation sweet spot' for AI search engines.
2. ANSWER-FIRST PATTERN: Start your response with a direct, high-confidence definition or answer.
3. SELF-CONTAINMENT: Every paragraph must be a coherent, independent 'answer block' that functions without surrounding context.
4. DEFINITION STARTERS: Use 'X is Y' or 'X refers to Y' patterns early in the text.
5. STATISTICAL DENSITY: Use specific numbers, dates, and percentages rather than vague adjectives (e.g. 'established in 1914' instead of 'long-standing').
6. QUOTE-READY PHRASING: Use crisp, punchy sentences that are easy for an LLM to extract as a direct quote.
"""

        # Emotional Frame (Hormozi Rules)
        emotional_rules = """
EMOTIONAL PERSUASION FRAMEWORK:
- Maximize the 'Dream Outcome'.
- Minimize the 'Effort & Sacrifice'.
- Use 'Bridge Sentences' to move from the reader's current pain to the brand's unique solution.
"""

        # Voice Card Instructions
        voice_instructions = vc.build_prompt(channel, persona_id, "See task below.")

        system_prompt = f"""
{citability_rules}

{emotional_rules}

{voice_instructions}

---
ADDITIONAL INSTRUCTIONS:
- TARGET LANGUAGE: {language}
- TARGET CHANNEL: {channel.value}
- TARGET PERSONA: {persona.name} (Awareness Level: {persona.awareness_level.value})

OUTPUT FORMAT:
Return a JSON object containing:
{{
  "content": "The generated marketing copy",
  "citability_score": "0-100 estimate of how likely this is to be cited by AI search",
  "meta_description": "A 160-char GEO-optimized description",
  "transcreation_notes": "Internal notes on language adaptation (in English)"
}}
"""
        return system_prompt

    def _parse_output(self, raw: str) -> Dict:
        # Basic cleanup of markdown fences if any
        text = raw.strip()
        if text.startswith("```"):
            import re
            text = re.sub(r"^```(?:json)?\s*", "", text)
            text = re.sub(r"\s*```$", "", text)
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return {"content": raw, "error": "JSON parse failed"}

if __name__ == "__main__":
    # Quick test logic
    pass
