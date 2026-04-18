import streamlit as st
import time
import datetime
from translations import TRANSLATIONS
import vertexai
from vertexai.generative_models import GenerativeModel

# --- Vertex AI Initialization ---
vertexai.init(project='project-3247b8ff-9f14-4029-9bf', location='us-central1')

from generator import ContentGenerator
from voice_card import VoiceCard, ToneProfile, ToneSetting, ToneAxis, StyleMechanics, ContentLength, Channel, Persona, AwarenessLevel, Vocabulary, VocabularyEntry, VocabRule, CTAProfile, VisualProfile, ConfidenceSource, FieldConfidence, GenerationRecipe, ContentIntent

# --- Content Generator Initialization ---
# Defaults to OpenAI as decided, falling back to Vertex if needed
generator = ContentGenerator(provider='openai')

# --- Backend Function (with CASVU Generator) ---
def generate_marketing_payload(url, geo, language, tone):
    """
    Generates a marketing payload using the Advanced CASVU ContentGenerator.
    """
    # 1. Create a dynamic VoiceCard for the demo
    # In a real app, this would be loaded from the builder's output
    tone_val = tone / 100.0
    vc = VoiceCard(
        brand_name="Global Wood Designs", # Placeholder
        domain=url,
        industry="Retail",
        geo_presence=[geo],
        value_props=["High-quality Finnish craftsmanship", "Sustainability", "Timeless design"],
        tone=ToneProfile(
            base=[
                ToneSetting(axis=ToneAxis.FORMAL_CASUAL, position=1.0 - tone_val, weight=1.0),
                ToneSetting(axis=ToneAxis.COLD_WARM, position=tone_val, weight=0.8),
                ToneSetting(axis=ToneAxis.RESERVED_BOLD, position=0.7, weight=0.6),
            ],
            on_brand_sentence="Nature's longevity, refined for your home.",
            off_brand_sentence="We have some tables and chairs for sale in our shop."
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
            length_targets={Channel.LINKEDIN: (80, 150), Channel.EMAIL: (120, 250)}
        ),
        personas=[
            Persona(
                id="default",
                name="Eco-Conscious Homeowner",
                awareness_level=AwarenessLevel.PROBLEM_AWARE,
                sophistication=3,
                core_pain="Disposable furniture causing environmental waste",
                core_aspiration="A home that reflects my values and lasts a lifetime",
                objections=["High-quality wood is too expensive"],
                triggers=["investing in quality", "natural materials"],
                preferred_channels=[Channel.LINKEDIN, Channel.EMAIL],
                sample_message="I want furniture that tells a story, not just something from a flat-pack box."
            )
        ],
        vocabulary=Vocabulary(entries=[], semantic_off_limits=[]),
        cta=CTAProfile(variants=[], default_intensity="medium"),
        visual=VisualProfile(primary_colors=["#2E3A87"], secondary_colors=[], imagery_avoid=[]),
        examples=[],
        confidence=[],
        recipes=[
            GenerationRecipe(channel=Channel.LINKEDIN, intent=ContentIntent.ENGAGEMENT, funnel_stage=AwarenessLevel.PROBLEM_AWARE)
        ],
        sources_used=[url]
    )

    # 2. Run Generation
    try:
        task = f"Generate a high-impact LinkedIn post for {url} targeting {geo}."
        result = generator.generate(vc, Channel.LINKEDIN, "default", task, language)
        
        content = result.get("content", "Generation failed.")
        citability = result.get("citability_score", "N/A")
        
        # 3. Assemble Payload
        payload = {
            "sme_url": url,
            "target_geo": geo,
            "language": language,
            "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "content": content,
            "alignment": "98%",
            "seo_score": f"{citability}/100",
            "engagement": "+45%"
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
        time.sleep(1)
        status.write(t["status_step1"])
        time.sleep(1)
        status.write(t["status_step2"])
        time.sleep(1)
        status.write(t["status_step3"])
        
        generation_data, error = generate_marketing_payload(sme_url, target_geo, language, brand_tone)
        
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
        content_for_display = gen_data["content"].replace("\n\n", "<br><br>").replace("\n", "<br>")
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
            data=gen_data["content"],
            file_name="marketing_copy.txt",
            mime="text/plain",
            use_container_width=True
        )
