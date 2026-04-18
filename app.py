import streamlit as st
import time
import datetime
from ui.translations import TRANSLATIONS
import vertexai
from vertexai.generative_models import GenerativeModel

# --- Vertex AI Initialization ---
vertexai.init(project='project-3247b8ff-9f14-4029-9bf', location='us-central1')

from dotenv import load_dotenv
load_dotenv()

from core.generator import ContentGenerator
from voice_card import VoiceCard, ToneProfile, ToneSetting, ToneAxis, StyleMechanics, ContentLength, Channel, Persona, AwarenessLevel, Vocabulary, VocabularyEntry, VocabRule, CTAProfile, VisualProfile, ConfidenceSource, FieldConfidence, GenerationRecipe, ContentIntent
from voice_card.scraper import scrape_brand
from voice_card.builder import build_voice_card

# --- Content Generator Initialization ---
# Defaults to OpenAI as decided, falling back to Vertex if needed
generator = ContentGenerator(provider='openai')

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
        
        # 4. Assemble Payload
        payload = {
            "sme_url": url,
            "target_geo": geo,
            "language": language,
            "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "content": content,
            "alignment": "98%", # Placeholder for UI
            "seo_score": f"{citability}/100",
            "engagement": "+45%" # Placeholder for UI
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
    
    m1, m2, m3 = st.columns(3)
    m1.metric(label=t["metric_alignment_label"], value=gen_data["alignment"])
    m2.metric(label=t["metric_seo_label"], value=gen_data["seo_score"])
    m3.metric(label=t["metric_engagement_label"], value=gen_data["engagement"])

    st.write("---")

    col1, col2 = st.columns(2)
    with col1:
        st.header(t["output_header_dna"])
        st.markdown("""
        **Primary Colors:**
        - `#2E3A87` (Dominant)
        - `#FFFFFF` (Background)
        - `#F2B705` (Accent)

        **Typography:**
        - **Headings:** 'Montserrat', Bold
        - **Body:** 'Lato', Regular

        **Visual Identity Analysis:**
        The brand projects a professional and trustworthy image through its use of a dominant blue. The yellow accent adds a touch of innovation and energy. The typography is modern and highly readable, suggesting clarity and user-friendliness.
        """)

    with col2:
        st.header(t["output_header_content"])
        
        raw_content = gen_data["content"]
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
