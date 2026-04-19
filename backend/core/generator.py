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
    import google.generativeai as genai
    HAS_GEMINI = True
except ImportError:
    HAS_GEMINI = False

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
                raise ImportError("google-generativeai not installed.")
            api_key = os.environ.get("GEMINI_API_KEY")
            if not api_key:
                raise ValueError("GEMINI_API_KEY not found in environment.")
            genai.configure(api_key=api_key)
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
        system_prompt = self._build_master_system_prompt(voice_card, channel, persona_id, language, task)
        
        # 2. Build the User Prompt
        user_prompt = f"TASK: {task}\n\nDeliver the content in {language}."
        
        if context_brief:
            user_prompt += "\n\n--- COMPETITIVE INTELLIGENCE (ARBITRAGE CONTEXT) ---\n"
            for k, v in context_brief.items():
                user_prompt += f"{k.upper()}: {v}\n"
            user_prompt += "INSTRUCTION: Use the above insights to beat these competitors by counter-programming a superior post. Do not copy them; out-position them."
        
        user_prompt += "\n\nIf the language is not English, also provide a short English summary of the approach used."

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
            model = genai.GenerativeModel(self.model_name)
            full_prompt = f"SYSTEM: {system_prompt}\n\nUSER: {user_prompt}\n\nReturn JSON ONLY."
            response = model.generate_content(full_prompt, request_options={"timeout": 60.0})
            raw_output = response.text
        else:
            # Vertex AI logic
            model = GenerativeModel(self.model_name)
            full_prompt = f"{system_prompt}\n\n{user_prompt}\n\nReturn JSON ONLY."
            response = model.generate_content(full_prompt)
            raw_output = response.text

        return self._parse_output(raw_output)

    def _build_master_system_prompt(self, vc: VoiceCard, channel: Channel, persona_id: str, language: str, task: str) -> str:
        """
        Combines the VoiceCard logic with the Phase 1 GEO-SEO Master Prompt rules dynamically loaded.
        """
        persona = vc.get_persona(persona_id)
        recipe = vc.get_recipe(channel, persona_id)
        
        # Load the elite GEO-SEO Master Prompt dynamically
        prompt_path = os.path.join(os.path.dirname(__file__), "..", "docs", "hackathon", "phase1_master_prompt.md")
        master_rules = ""
        try:
            if os.path.exists(prompt_path):
                with open(prompt_path, "r", encoding="utf-8") as f:
                    content = f.read()
                    if "## 1. THE MASTER PROMPT" in content:
                        master_rules = content.split("## 1. THE MASTER PROMPT (Full Version)")[1].split("---")[0].strip()
                        master_rules = master_rules.replace("```", "").strip()
        except Exception as e:
            print(f"DEBUG: Could not load master prompt: {e}")

        if not master_rules:
            # Fallback
            master_rules = "CORE CITABILITY RULES:\\n1. THE 134-167 WORD RULE\\n2. ANSWER-FIRST PATTERN"

        # Voice Card Instructions
        voice_instructions = vc.build_prompt(channel, persona_id, "See task below.")

        # Determine if we need a custom schema based on task instructions
        custom_schema_requested = any(key in task.lower() for key in ["hero_headline", "features", "cta_text", "json structure"])
        
        output_format = f"""
OUTPUT FORMAT:
Return a JSON object containing:
{{
  "content": "The generated marketing copy",
  "citability_score": "0-100 estimate of how likely this is to be cited by AI search",
  "meta_description": "A 160-char GEO-optimized description",
  "transcreation_notes": "Internal notes on language adaptation (in English)"
}}
"""
        if custom_schema_requested:
            output_format = f"""
OUTPUT FORMAT:
Return a JSON object that satisfies the TASK requirement exactly. 
Include "citability_score" (0-100) and "transcreation_notes" as additional fields if they don't conflict with the requested schema.
"""

        system_prompt = f"""
{master_rules}

{voice_instructions}

---
ADDITIONAL INSTRUCTIONS:
- TARGET LANGUAGE: {language}
- TARGET CHANNEL: {channel.value}
- TARGET PERSONA: {persona.name} (Awareness Level: {persona.awareness_level.value})

{output_format}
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
