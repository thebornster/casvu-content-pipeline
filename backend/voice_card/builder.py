"""
builder.py — Stage 2: raw brand text → VoiceCard

Usage:
    from builder import build_voice_card

    with open("brand_text.txt") as f:
        raw = f.read()

    vc = build_voice_card(raw, domain="acme.com")
    print(vc.brand_name)
    print(vc.model_dump_json(indent=2))
"""

import os
import json
import re
from openai import OpenAI
from voice_card import (
    VoiceCard, ToneProfile, ToneSetting, ToneAxis, ConflictResolutionRule,
    StyleMechanics, ContentLength, Persona, AwarenessLevel, Channel,
    Vocabulary, VocabularyEntry, VocabRule, CTAProfile, CTAVariant,
    CTAIntensity, VisualProfile, ContentExample, FunnelStage, ContentIntent,
    FieldConfidence, ConfidenceSource, GenerationRecipe,
)

# ─── BUILDER SYSTEM PROMPT ───────────────────────────────────────────────────
# This is the hardest prompt in the pipeline.
# Goal: extract brand personality reliably enough to generate on-brand content.
# Strategy: few-shot with the Lumio example, then structured JSON output.

SYSTEM_PROMPT = """You are a brand strategist and JSON extraction engine.

Your job: read raw brand content (website copy, social posts, about pages, press) and extract a structured brand Voice Card.

The Voice Card captures:
- Who the brand is (name, industry, value props)
- How they write (tone axes on 0.0–1.0 scales, vocabulary rules, style)
- Who they're writing for (personas with awareness levels and pain points)
- Visual Identity (colors, imagery style, logo descriptors inferred from their language and self-description)
- What they want readers to do (CTAs)

OUTPUT RULES — non-negotiable:
1. Return valid JSON only. No preamble, no explanation, no markdown fences.
2. Every field must be present. Use sensible defaults if evidence is thin.
3. Confidence scores reflect how much evidence you actually found:
   - 0.9+ = multiple clear examples in the source text
   - 0.6–0.9 = one clear signal or consistent implication
   - 0.3–0.6 = inferred, weak signal
   - below 0.3 = guessed from category norms, flag for SME review
4. Confidence source — use ONLY these exact string values, nothing else:
   "brand_document", "past_posts", "web_research", "manual_override", "default"
   When extracting from scraped website copy, use "web_research".
   When the user provides past social posts, use "past_posts".
5. recipes[].example_count must be an integer between 1 and 5. Never 0.

TONE AXIS GUIDE (position is 0.0 to 1.0):
- formal_casual: 0.0 = corporate formal, 1.0 = friend texting you
- serious_playful: 0.0 = no jokes ever, 1.0 = brand personality is the product
- cold_warm: 0.0 = data sheet, 1.0 = feels like a person who cares
- reserved_bold: 0.0 = understated, 1.0 = strong claims, commands attention
- generic_specific: 0.0 = broad strokes, 1.0 = real numbers, named things
- passive_direct: 0.0 = "you might consider", 1.0 = "do this now"

AWARENESS LEVELS for personas:
- unaware: doesn't know the problem exists
- problem_aware: knows the pain, doesn't know solutions exist
- solution_aware: knows solutions exist, comparing options
- product_aware: knows this product, hasn't bought
- most_aware: existing customer or very close to buying

VOCABULARY RULES:
- never: hard ban, zero exceptions (e.g. "revolutionary", "synergy", "game-changer")
- prefer: use when natural (e.g. brand's own coined terms, preferred framing)
- avoid: use rarely, only if no better option

DEFAULT RECIPES — always include these four unless the brand clearly doesn't use a channel:
1. LinkedIn: intent=engagement, funnel_stage=awareness
2. Email: intent=conversion, funnel_stage=consideration  
3. Instagram: intent=storytelling, funnel_stage=awareness
4. Landing Page: intent=educational, funnel_stage=awareness

Here is a complete example of the JSON structure you must return:

{
  "brand_name": "Lumio",
  "domain": "lumio.io",
  "industry": "B2B SaaS",
  "geo_presence": ["US", "UK"],
  "value_props": ["async collaboration", "no-meeting culture", "replaces standups"],
  "tone": {
    "base": [
      {"axis": "formal_casual", "position": 0.7, "weight": 0.9},
      {"axis": "reserved_bold", "position": 0.8, "weight": 0.8},
      {"axis": "passive_direct", "position": 0.75, "weight": 0.6},
      {"axis": "serious_playful", "position": 0.3, "weight": 0.5},
      {"axis": "cold_warm", "position": 0.5, "weight": 0.4},
      {"axis": "generic_specific", "position": 0.8, "weight": 0.7}
    ],
    "conflict_resolution": "channel_wins",
    "channel_overrides": {
      "instagram": {"formal_casual": 0.85, "serious_playful": 0.55}
    },
    "on_brand_sentence": "Standups are theatre. Ship the update, skip the meeting.",
    "off_brand_sentence": "We're excited to share our innovative solution for modern teams."
  },
  "style": {
    "avg_sentence_length": "short",
    "paragraph_max_sentences": 3,
    "use_questions": true,
    "use_em_dash": true,
    "use_ellipsis": false,
    "oxford_comma": true,
    "capitalization_style": "sentence case",
    "bullet_point_policy": "use sparingly — max 4 bullets, only when list is genuinely clearer",
    "spell_out_numbers_below": 10,
    "length_targets": {
      "linkedin": [80, 150],
      "email": [120, 250],
      "instagram": [40, 80],
      "ad_copy": [15, 40],
      "landing_page": [200, 400]
    }
  },
  "personas": [
    {
      "id": "eng-lead",
      "name": "Engineering Lead",
      "awareness_level": "problem_aware",
      "sophistication": 4,
      "core_pain": "Daily standups break deep work and produce no real signal",
      "core_aspiration": "A team that ships fast without constant synchronisation overhead",
      "objections": ["We've tried async before and it fell apart", "My team won't adopt another tool"],
      "triggers": ["wasted morning", "context switching", "interrupted flow state"],
      "preferred_channels": ["linkedin", "email"],
      "sample_message": "I'm drowning in meetings that could've been a Slack message."
    }
  ],
  "vocabulary": {
    "entries": [
      {"term": "revolutionary", "rule": "never", "rationale": "overused, erodes trust"},
      {"term": "synergy", "rule": "never", "rationale": "corporate jargon"},
      {"term": "game-changer", "rule": "never", "rationale": "meaningless"},
      {"term": "async", "rule": "prefer", "rationale": null},
      {"term": "ship", "rule": "prefer", "rationale": null}
    ],
    "semantic_off_limits": [
      "implying meetings are inherently good",
      "suggesting the product requires heavy onboarding"
    ]
  },
  "cta": {
    "variants": [
      {"text": "See how it works →", "intensity": "soft", "channel": null, "awareness_level": null},
      {"text": "Start your free trial", "intensity": "medium", "channel": "email", "awareness_level": null},
      {"text": "Cut your standups. Try Lumio free.", "intensity": "hard", "channel": "linkedin", "awareness_level": "product_aware"}
    ],
    "default_intensity": "medium",
    "global_intensity_ceiling": "hard"
  },
  "visual": {
    "primary_colors": ["#1A1A2E", "#E94560"],
    "secondary_colors": ["#F5F5F5", "#0F3460"],
    "font_primary": null,
    "font_secondary": null,
    "imagery_style": "candid team shots, natural office light",
    "imagery_avoid": ["stock photo smiles", "generic laptop users"],
    "logo_usage_notes": null
  },
  "examples": [
    {
      "channel": "linkedin",
      "funnel_stage": "awareness",
      "intent": "engagement",
      "persona_id": "eng-lead",
      "content": "Your 9am standup costs more than you think.\\n\\n6 engineers × 30 min = 3 hours of senior salary. Daily.\\n\\nThat's 60 hours a month. Gone.\\n\\nWhat did you actually ship because of it?",
      "why_on_brand": "Opens with a provocation, uses real numbers, ends with a challenge not a pitch.",
      "why_it_works": "Engineering leads feel this immediately — it quantifies a pain they've dismissed as minor."
    }
  ],
  "confidence": [
    {"field": "tone", "score": 0.75, "source": "past_posts", "source_count": 5},
    {"field": "vocabulary", "score": 0.6, "source": "web_research", "source_count": 1},
    {"field": "personas", "score": 0.5, "source": "web_research", "source_count": 1},
    {"field": "visual", "score": 0.4, "source": "web_research", "source_count": 1}
  ],
  "recipes": [
    {
      "channel": "linkedin",
      "persona_id": null,
      "intent": "engagement",
      "funnel_stage": "awareness",
      "example_count": 2,
      "output_schema": {
        "hook": "string — opening line, stops the scroll",
        "body": "string — 3-5 short paragraphs",
        "cta": "string — closing line or question"
      }
    },
    {
      "channel": "email",
      "persona_id": null,
      "intent": "conversion",
      "funnel_stage": "consideration",
      "example_count": 1,
      "output_schema": {
        "subject_line": "string — email subject, under 50 chars",
        "preview_text": "string — preview snippet, under 90 chars",
        "body": "string — email body",
        "cta": "string — primary call to action button text"
      }
    },
    {
      "channel": "instagram",
      "persona_id": null,
      "intent": "storytelling",
      "funnel_stage": "awareness",
      "example_count": 1,
      "output_schema": {
        "caption": "string — instagram caption",
        "hashtags": "list[string] — 5-8 hashtags"
      }
    }
  ],
  "version": 1,
  "sources_used": []
}"""

USER_PROMPT_TEMPLATE = """Extract a Voice Card from the following brand content.

DOMAIN: {domain}
PAST POSTS (if any):
{past_posts}

BRAND CONTENT:
{brand_text}

Return JSON only. No preamble. No markdown fences."""

# ─── MAIN BUILDER FUNCTION ───────────────────────────────────────────────────

def build_voice_card(
    brand_text: str,
    domain: str,
    past_posts: str = "",
    model: str = "gpt-4o",
    temperature: float = 0.2,   # low — we want consistent extraction, not creativity
    max_retries: int = 2,
) -> VoiceCard:
    """
    Takes raw brand text and returns a validated VoiceCard.

    Args:
        brand_text:  Scraped homepage + about + LinkedIn copy concatenated.
        domain:      e.g. "acme.com" — helps the model anchor brand identity.
        past_posts:  Optional string of the brand's last 5 posts, one per line.
        model:       OpenAI model to use. gpt-4o recommended.
        temperature: Keep low for extraction tasks.
        max_retries: How many times to retry on JSON parse failure.

    Returns:
        A fully validated VoiceCard instance.

    Raises:
        ValueError: If the LLM returns invalid JSON or the JSON doesn't
                    match the VoiceCard schema after max_retries attempts.
    """
    # Lazy initialization to avoid top-level AI client crashes
    client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))

    user_prompt = USER_PROMPT_TEMPLATE.format(
        domain=domain,
        past_posts=past_posts.strip() or "(none provided)",
        brand_text=brand_text.strip(),
    )

    last_error = None

    for attempt in range(max_retries + 1):
        if attempt > 0:
            print(f"[builder] Retry {attempt}/{max_retries} after error: {last_error}")

        response = client.chat.completions.create(
            model=model,
            temperature=temperature,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            # Ask the API to enforce JSON — eliminates markdown fences and preamble
            response_format={"type": "json_object"},
        )

        raw = response.choices[0].message.content

        try:
            data = _parse_and_clean(raw, domain)
            vc = VoiceCard.model_validate(data)
            print(f"[builder] Voice Card built for '{vc.brand_name}' "
                  f"({len(vc.personas)} persona(s), "
                  f"{len(vc.recipes)} recipe(s))")
            return vc

        except (json.JSONDecodeError, ValueError) as e:
            last_error = str(e)
            # On retry, append the error to the user prompt so the model
            # can self-correct — works better than a generic retry.
            user_prompt += f"\n\nPREVIOUS ATTEMPT FAILED: {last_error}\nFix the issue and try again."

    raise ValueError(
        f"Failed to build Voice Card after {max_retries + 1} attempts. "
        f"Last error: {last_error}"
    )


def _parse_and_clean(raw: str, domain: str) -> dict:
    """
    Parse raw LLM output into a dict, fixing the most common issues:
    - Markdown fences (```json ... ```) — shouldn't happen with json_object
      mode but defensive handling doesn't hurt
    - length_targets as list tuples (JSON doesn't have tuples, the model
      returns arrays which need converting back)
    - Missing sources_used field
    """
    # Strip markdown fences if present despite json_object mode
    text = re.sub(r"^```(?:json)?\s*", "", raw.strip())
    text = re.sub(r"\s*```$", "", text)

    data = json.loads(text)

    # Ensure sources_used is present
    if "sources_used" not in data:
        data["sources_used"] = [domain]

    # length_targets: JSON arrays → tuples so Pydantic's Dict[Channel, Tuple]
    # validation passes. The model returns [[80, 150], ...] not (80, 150).
    style = data.get("style", {})
    lt = style.get("length_targets", {})
    if lt:
        style["length_targets"] = {
            k: tuple(v) if isinstance(v, list) else v
            for k, v in lt.items()
        }

    return data


# ─── CLI HELPER — quick test without writing a test script ───────────────────

if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python builder.py <path_to_brand_text.txt> [domain]")
        print("       OPENAI_API_KEY must be set in environment")
        sys.exit(1)

    path = sys.argv[1]
    domain = sys.argv[2] if len(sys.argv) > 2 else "unknown.com"

    with open(path) as f:
        text = f.read()

    vc = build_voice_card(text, domain=domain)

    out_path = path.replace(".txt", "_voice_card.json")
    with open(out_path, "w") as f:
        f.write(vc.model_dump_json(indent=2))

    print(f"[builder] Saved to {out_path}")

    # Print a quick summary
    print(f"\n--- VOICE CARD SUMMARY ---")
    print(f"Brand:      {vc.brand_name}")
    print(f"Industry:   {vc.industry}")
    print(f"Value props: {', '.join(vc.value_props)}")
    print(f"Personas:   {[p.name for p in vc.personas]}")
    print(f"Channels:   {[r.channel for r in vc.recipes]}")
    print(f"\nConfidence flags (fields below 0.5 effective score):")
    for fc in vc.confidence:
        if fc.effective_score < 0.5:
            print(f"  ⚠  {fc.field}: {fc.effective_score:.2f} ({fc.source})")