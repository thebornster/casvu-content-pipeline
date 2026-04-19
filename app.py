import streamlit as st
import time
import datetime
from ui.translations import TRANSLATIONS
import vertexai
from vertexai.generative_models import GenerativeModel

# --- Vertex AI Initialization ---
vertexai.init(project='project-3247b8ff-9f14-4029-9bf', location='us-central1')

from dotenv import load_dotenv
load_dotenv(override=True)

from core.generator import ContentGenerator
from voice_card import VoiceCard, ToneProfile, ToneSetting, ToneAxis, StyleMechanics, ContentLength, Channel, Persona, AwarenessLevel, Vocabulary, VocabularyEntry, VocabRule, CTAProfile, VisualProfile, ConfidenceSource, FieldConfidence, GenerationRecipe, ContentIntent
from voice_card.scraper import scrape_brand
from voice_card.builder import build_voice_card
import logging
from engagement_model.predictor import EngagementPredictor
from core.spymaster import Spymaster

# --- Content Generator Initialization ---
# Defaults to OpenAI as decided, falling back to Vertex if needed
generator = ContentGenerator(provider='openai')

# --- Predictor Initialization ---
try:
    engagement_predictor = EngagementPredictor()
except Exception as e:
    logging.warning(f"Failed to load EngagementPredictor: {e}")
    engagement_predictor = None

# --- Spymaster Initialization ---
spymaster = Spymaster(generator, engagement_predictor)

# --- Backend Function (with CASVU Generator) ---
def generate_marketing_payload(url, geo, language, tone, status, t):
    """
    Generates a marketing payload using the Advanced CASVU ContentGenerator.
    """
    try:
        # 1. Scrape Website
        status.write(t["status_step1"])
        scrape_result = scrape_brand(url, verbose=False)
        
        # 2. Build VoiceCard
        status.write(t["status_step2"])
        vc = build_voice_card(
            brand_text=scrape_result.brand_text,
            domain=scrape_result.domain,
            past_posts=scrape_result.past_posts
        )
        
        # 3. Run Generation
        status.write(t["status_step3"])
        task = f"Generate a high-impact LinkedIn post for {url} targeting {geo}."
        
        # Use the first dynamically generated persona, or 'default'
        persona_id = vc.personas[0].id if vc.personas else "default"
        
        result = generator.generate(vc, Channel.LINKEDIN, persona_id, task, language)
        
        content = result.get("content", "Generation failed.")
        citability = result.get("citability_score", "N/A")
        
        # Normalize content to a string for prediction and display
        if isinstance(content, dict):
            content = "\n\n".join(f"{k.replace('_', ' ').title()}:\n{v}" for k, v in content.items())
        else:
            content = str(content)
        
        # Predict Engagement
        engagement_tier = "unknown"
        engagement_probs = {}
        engagement_advice = ""
        needs_review = True
        
        if engagement_predictor and content.strip():
            try:
                pred = engagement_predictor.predict(content, verbose=False)
                engagement_tier = pred["tier"]
                engagement_probs = pred["probabilities"]
                engagement_advice = pred.get("advice", "")
                needs_review = engagement_tier in ["low", "medium"]
            except Exception as e:
                logging.warning(f"Predictor failed during generation: {e}")
        
        # 4. Assemble Payload
        payload = {
            "post": content,
            "engagement_tier": engagement_tier,
            "engagement_probs": engagement_probs,
            "engagement_advice": engagement_advice,
            "needs_review": needs_review,
            "sme_url": url,
            "target_geo": geo,
            "language": language,
            "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "citability_score": citability,
        }
        return payload, None
    except Exception as e:
        return None, f"Generator error: {str(e)}"

# --- Utility Functions ---
def delete_generation(url_key, index):
    """Callback to delete a specific generation from the history."""
    deleted_gen = st.session_state.history[url_key][index]
    del st.session_state.history[url_key][index]
    if not st.session_state.history[url_key]:
        del st.session_state.history[url_key]
    
    if st.session_state.last_generation and st.session_state.last_generation['timestamp'] == deleted_gen['timestamp']:
        st.session_state.last_generation = None

# --- State and Language Initialization ---
if 'history' not in st.session_state or not isinstance(st.session_state.history, dict):
    st.session_state.history = {}
if 'last_generation' not in st.session_state:
    st.session_state.last_generation = None
if 'ui_lang' not in st.session_state:
    st.session_state.ui_lang = 'en'

LANG_MAP = {'EN': 'en', 'FI': 'fi', 'SV': 'sv'}
LANG_OPTIONS = list(LANG_MAP.keys())
_, col_lang = st.columns([0.8, 0.2])
with col_lang:
    selected_lang_key = st.radio("Language", LANG_OPTIONS, horizontal=True, label_visibility="collapsed", key="lang_radio")
    st.session_state.ui_lang = LANG_MAP[selected_lang_key]

t = TRANSLATIONS[st.session_state.ui_lang]

# --- Page Configuration ---
st.set_page_config(layout="wide", page_title=t["page_title"])

# --- Custom CSS for button centering ---
st.markdown(f"""
<style>
button[title="{t['delete_tooltip']}"] {{
    display: flex;
    justify-content: center;
    align-items: center;
}}
</style>
""", unsafe_allow_html=True)

# --- Sidebar ---
with st.sidebar:
    st.header(t["settings_header"])
    sme_url = st.text_input(t["sme_url_label"])
    target_geo = st.selectbox(t["target_geo_label"], ["Finland", "Germany", "UK"])
    language = st.selectbox(t["language_label"], ["Finnish", "English", "German", "Spanish", "French", "Italian"])
    brand_tone = st.slider(t["brand_tone_label"], 0, 100, 50)

    st.write("---")
    st.subheader("🕵️ Spymaster")
    competitor_urls_input = st.text_area(
        "Competitor URLs (one per line)",
        placeholder="https://competitor1.com\nhttps://competitor2.com",
        height=100,
        key="competitor_urls"
    )
    run_spy_button = st.button("Run Competitive Analysis", use_container_width=True, key="spy_btn")

    with st.expander(t["history_expander"], expanded=True):
        if not st.session_state.history:
            st.write(t["history_empty"])
        else:
            for url, generations in st.session_state.history.items():
                with st.expander(url):
                    for i, gen_data in enumerate(generations):
                        col1, col2 = st.columns([0.8, 0.2])
                        with col1:
                            if st.button(gen_data['timestamp'], key=f"view_{url}_{i}", use_container_width=True):
                                st.session_state.last_generation = gen_data
                                st.rerun()
                        with col2:
                            st.button("🗑️", key=f"delete_{url}_{i}", use_container_width=True,
                                      on_click=delete_generation, args=(url, i),
                                      help=t["delete_tooltip"])

# --- Main Page Content ---
st.title(t["main_title"])
st.subheader(t["subheader"])

analyze_button = st.button(t["analyze_button"], use_container_width=True)

if analyze_button:
    if not sme_url:
        st.warning(t["url_required_warning"])
        st.stop()
    if not (sme_url.startswith('http') or sme_url.startswith('www')):
        st.error(t["url_format_error"])
        st.stop()

    with st.status(t["status_init"]) as status:
        generation_data, error = generate_marketing_payload(sme_url, target_geo, language, brand_tone, status, t)
        
        if error:
            st.error(error)
            st.stop()

        status.update(label=t["status_complete"], state="complete")

    st.session_state.last_generation = generation_data
    history_key = sme_url if sme_url else t["history_untitled"]
    st.session_state.history.setdefault(history_key, []).insert(0, generation_data)
    st.rerun()

# --- Output Display ---
if st.session_state.last_generation:
    gen_data = st.session_state.last_generation
    
    st.caption(f"{t['generation_timestamp_label']}: {gen_data['timestamp']}")
    
    tier = gen_data.get('engagement_tier', 'unknown')
    citability = gen_data.get('citability_score', 'N/A')
    probs = gen_data.get('engagement_probs', {})
    high_prob = probs.get('high', 0) if isinstance(probs, dict) else 0

    m1, m2, m3 = st.columns(3)
    m1.metric(label="GEO Citability", value=f"{citability}/100" if citability != 'N/A' else 'N/A')
    m2.metric(label="Predicted Tier", value=tier.capitalize())
    m3.metric(label="High Engagement Prob", value=f"{high_prob:.0%}" if isinstance(high_prob, float) else "N/A")

    st.write("---")

    col1, col2 = st.columns(2)
    with col1:
        st.header("📊 Engagement Breakdown")
        if probs and isinstance(probs, dict):
            for t_name in ["high", "medium", "low"]:
                prob_val = probs.get(t_name, 0)
                bar = "█" * int(prob_val * 30)
                arrow = " ◄" if t_name == tier else ""
                st.markdown(f"**{t_name.capitalize()}**: `{prob_val:.1%}` {bar}{arrow}")
        else:
            st.info("Engagement probabilities not available for this generation.")

    with col2:
        st.header(t["output_header_content"])
        
        raw_content = gen_data.get("post", gen_data.get("content", ""))
        if isinstance(raw_content, dict):
            raw_content = "\n\n".join(f"**{k.replace('_', ' ').title()}**:\n{v}" for k, v in raw_content.items())
        else:
            raw_content = str(raw_content)
            
        content_for_display = raw_content.replace("\n\n", "<br><br>").replace("\n", "<br>")
        st.markdown(
            f"""
            <div style="background-color: #262730; color: #FFFFFF; border-radius: 10px; padding: 20px; border: 1px solid #444; min-height: 250px;">
            {content_for_display}
            </div>
            """,
            unsafe_allow_html=True
        )
        st.download_button(
            label=t["download_button_label"],
            data=raw_content,
            file_name="marketing_copy.txt",
            mime="text/plain",
            use_container_width=True
        )

        if gen_data.get("needs_review"):
            st.warning("⚠️ This post is predicted to have Low or Medium engagement.")
            if gen_data.get("engagement_advice"):
                with st.expander("See Engagement Advice"):
                    for line in gen_data["engagement_advice"].split("\n"):
                        st.write(line)
        elif gen_data.get("engagement_tier") == "high":
            st.success("🔥 This post is predicted to have High engagement!")

# ─── Spymaster Section ────────────────────────────────────────────────────────
if 'spy_result' not in st.session_state:
    st.session_state.spy_result = None

if run_spy_button:
    urls_raw = competitor_urls_input.strip()
    if not urls_raw:
        st.warning("Please enter at least one competitor URL in the sidebar.")
        st.stop()
    if not sme_url:
        st.warning("Please enter your own brand URL first so we can build your VoiceCard.")
        st.stop()

    comp_urls = [u.strip() for u in urls_raw.splitlines() if u.strip()]

    with st.status("🕵️ Running Competitive Analysis...") as spy_status:
        try:
            spy_status.write("Building your brand VoiceCard...")
            scrape_result = scrape_brand(sme_url, verbose=False)
            vc = build_voice_card(
                brand_text=scrape_result.brand_text,
                domain=scrape_result.domain,
                past_posts=scrape_result.past_posts
            )
            persona_id = vc.personas[0].id if vc.personas else "default"

            spy_status.write(f"Harvesting content from {len(comp_urls)} competitor(s)...")
            spy_result = spymaster.analyze_competitors(
                competitor_urls=comp_urls,
                voice_card=vc,
                persona_id=persona_id,
                language=language,
            )
            st.session_state.spy_result = spy_result
            spy_status.update(label="Competitive analysis complete!", state="complete")
        except Exception as e:
            st.error(f"Spymaster error: {e}")
            st.stop()
    st.rerun()

if st.session_state.spy_result:
    spy = st.session_state.spy_result

    if spy.get("error"):
        st.error(spy["error"])
    else:
        st.write("---")
        st.header("🕵️ Competitive Intelligence Report")

        # Metrics row
        s1, s2, s3 = st.columns(3)
        s1.metric("Competitors Analyzed", spy["competitors_analyzed"])
        s2.metric("Chunks Scored", spy["chunks_scored"])
        top_tier = spy["top_competitor_post"]["engagement_tier"].capitalize()
        s3.metric("Top Competitor Tier", top_tier)

        # Competitive Brief
        brief = spy["competitive_brief"]
        with st.expander("📊 Competitive Brief", expanded=True):
            st.markdown(f"**Core Topic:** {brief['core_topic']}")
            st.markdown(f"**Emotional Angle:** {brief['emotional_angle']}")
            st.markdown(f"**Hook Strategy:** {brief['hook_strategy']}")
            st.markdown(f"**Key Phrases:** {', '.join(brief['key_phrases'])}")
            st.markdown(f"**Why It Works:** {brief['why_it_works']}")

        # Top competitor post
        with st.expander("🔍 Top Competitor Post"):
            st.caption(f"Source: {spy['top_competitor_post']['source']} ({spy['top_competitor_post']['competitor_name']})")
            st.markdown(spy["top_competitor_post"]["text"])
            st.caption(f"Predicted engagement: {spy['top_competitor_post']['engagement_tier']} ({spy['top_competitor_post']['engagement_probability']:.0%} high prob)")

        # Counter-post
        st.subheader("⚔️ Your Counter-Post")
        counter = spy["counter_post"]
        counter_text = counter.get("text", "")
        if isinstance(counter_text, dict):
            counter_text = "\n\n".join(f"**{k.replace('_', ' ').title()}**:\n{v}" for k, v in counter_text.items())
        else:
            counter_text = str(counter_text)

        if counter_text:
            st.markdown(
                f"""
                <div style="background-color: #1a2e1a; color: #FFFFFF; border-radius: 10px; padding: 20px; border: 1px solid #2d5a2d; min-height: 200px;">
                {counter_text.replace(chr(10)+chr(10), '<br><br>').replace(chr(10), '<br>')}
                </div>
                """,
                unsafe_allow_html=True
            )
        else:
            st.warning("Counter-post text was empty. The LLM may have returned an unexpected format.")
            raw_gen = counter.get("raw_generation", {})
            if raw_gen:
                st.json(raw_gen)

        tier_col, prob_col = st.columns(2)
        with tier_col:
            if counter["engagement_tier"] == "high":
                st.success(f"🔥 Counter-post predicted: **{counter['engagement_tier'].capitalize()}** ({counter['engagement_probability']:.0%})")
            else:
                st.warning(f"Counter-post predicted: **{counter['engagement_tier'].capitalize()}** ({counter['engagement_probability']:.0%})")
        with prob_col:
            st.download_button(
                label="📥 Download Counter-Post",
                data=counter_text,
                file_name="counter_post.txt",
                mime="text/plain",
                use_container_width=True
            )

        if counter.get("engagement_advice"):
            with st.expander("💡 Engagement Advice"):
                for line in counter["engagement_advice"].split("\n"):
                    st.write(line)
