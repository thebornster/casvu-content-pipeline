import os
import json
from voice_card import (
    VoiceCard, ToneProfile, ToneSetting, ToneAxis, StyleMechanics, 
    ContentLength, Channel, Persona, AwarenessLevel, Vocabulary, 
    CTAProfile, VisualProfile, GenerationRecipe, ContentIntent
)
from generator import ContentGenerator

def run_test():
    print("🚀 Starting CASVU Generation Test...\n")
    
    # 1. Setup Mock VoiceCard
    vc = VoiceCard(
        brand_name="Kanniston Leipomo",
        domain="kannistonleipomo.fi",
        industry="Bakery",
        geo_presence=["Finland"],
        value_props=["Handmade since 1914", "Natural ingredients", "Helsinki local heritage"],
        tone=ToneProfile(
            base=[
                ToneSetting(axis=ToneAxis.FORMAL_CASUAL, position=0.3, weight=1.0),
                ToneSetting(axis=ToneAxis.COLD_WARM, position=0.9, weight=0.8),
            ],
            on_brand_sentence="Sourdough takes time, but the crust never lies.",
            off_brand_sentence="We sell affordable bread products for all consumers."
        ),
        style=StyleMechanics(
            avg_sentence_length=ContentLength.MEDIUM,
            paragraph_max_sentences=3,
            use_questions=True,
            use_em_dash=True,
            use_ellipsis=False,
            oxford_comma=True,
            capitalization_style="sentence case",
            bullet_point_policy="use sparingly",
            spell_out_numbers_below=10,
            length_targets={Channel.LINKEDIN: (80, 150)}
        ),
        personas=[
            Persona(
                id="foodie",
                name="Artisan Food Lover",
                awareness_level=AwarenessLevel.PROBLEM_AWARE,
                sophistication=4,
                core_pain="Industrial bread lacks flavor and soul",
                core_aspiration="Finding authentic, traditional flavors in a modern city",
                objections=["Artisan bread is too expensive"],
                triggers=["fresh smell", "traditional methods"],
                preferred_channels=[Channel.LINKEDIN],
                sample_message="I'm tired of supermarket bread that tastes like cardboard."
            )
        ],
        vocabulary=Vocabulary(entries=[], semantic_off_limits=[]),
        cta=CTAProfile(variants=[], default_intensity="medium"),
        visual=VisualProfile(primary_colors=["#4A3728"], secondary_colors=[], imagery_avoid=[]),
        examples=[],
        confidence=[],
        recipes=[
            GenerationRecipe(channel=Channel.LINKEDIN, intent=ContentIntent.STORYTELLING, funnel_stage=AwarenessLevel.PROBLEM_AWARE)
        ],
        sources_used=["manual"]
    )

    # 2. Initialize Generator
    # Note: Ensure OPENAI_API_KEY or Vertex credentials are set
    try:
        gen = ContentGenerator(provider="openai")
        print("✅ Generator initialized.")
        
        # 3. Generate
        print("📡 Calling LLM with Master Prompt rules...")
        result = gen.generate(
            voice_card=vc,
            channel=Channel.LINKEDIN,
            persona_id="foodie",
            task="Write a post about why our 100-year-old sourdough starter is the secret to Helsinki's best bread.",
            language="English"
        )
        
        # 4. Results
        print("\n--- GENERATION RESULT ---")
        print(f"CITABILITY SCORE: {result.get('citability_score')}/100")
        print(f"CONTENT:\n{result.get('content')}")
        print("\n--- META DESCRIPTION ---")
        print(result.get('meta_description'))
        print("\n--- TRANSCREATION NOTES ---")
        print(result.get('transcreation_notes'))
        
    except Exception as e:
        print(f"❌ Test failed: {str(e)}")
        print("\nTIP: Make sure your OPENAI_API_KEY is export in your terminal.")

if __name__ == "__main__":
    run_test()
