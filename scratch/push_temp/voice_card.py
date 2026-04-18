from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Tuple, ClassVar
from enum import Enum
from datetime import datetime


# ─── CONTROLLED VOCABULARIES ──────────────────────────────────────────────────

class Channel(str, Enum):
    EMAIL = "email"
    LINKEDIN = "linkedin"
    INSTAGRAM = "instagram"
    TIKTOK = "tiktok"
    FACEBOOK = "facebook"
    LANDING_PAGE = "landing_page"
    PUSH = "push_notification"
    AD = "ad_copy"

class ContentLength(str, Enum):
    SHORT = "short"
    MEDIUM = "medium"
    LONG = "long"

class AwarenessLevel(str, Enum):
    UNAWARE = "unaware"
    PROBLEM_AWARE = "problem_aware"
    SOLUTION_AWARE = "solution_aware"
    PRODUCT_AWARE = "product_aware"
    MOST_AWARE = "most_aware"

class CTAIntensity(str, Enum):
    SOFT = "soft"
    MEDIUM = "medium"
    HARD = "hard"

class FunnelStage(str, Enum):
    AWARENESS = "awareness"
    CONSIDERATION = "consideration"
    CONVERSION = "conversion"
    RETENTION = "retention"

class ContentIntent(str, Enum):
    EDUCATIONAL = "educational"
    STORYTELLING = "storytelling"
    CONVERSION = "conversion"
    ENGAGEMENT = "engagement"
    TRUST_BUILDING = "trust_building"

class VocabRule(str, Enum):
    ALWAYS = "always"
    PREFER = "prefer"
    AVOID = "avoid"
    NEVER = "never"

class ConfidenceSource(str, Enum):
    BRAND_DOCUMENT = "brand_document"
    PAST_POSTS = "past_posts"
    WEB_RESEARCH = "web_research"
    MANUAL_OVERRIDE = "manual_override"
    DEFAULT = "default"


# ─── TONE PRIMITIVES ──────────────────────────────────────────────────────────

class ToneAxis(str, Enum):
    """Six independent axes that together describe a brand voice."""
    FORMAL_CASUAL = "formal_casual"         # 0.0 = formal, 1.0 = casual
    SERIOUS_PLAYFUL = "serious_playful"     # 0.0 = serious, 1.0 = playful
    COLD_WARM = "cold_warm"                 # 0.0 = cold, 1.0 = warm
    RESERVED_BOLD = "reserved_bold"         # 0.0 = reserved, 1.0 = bold
    GENERIC_SPECIFIC = "generic_specific"   # 0.0 = generic, 1.0 = specific
    PASSIVE_DIRECT = "passive_direct"       # 0.0 = passive, 1.0 = direct


class ToneSetting(BaseModel):
    """A single axis position with an importance weight."""
    axis: ToneAxis
    position: float = Field(ge=0.0, le=1.0)  # where on the axis the brand sits
    weight: float = Field(ge=0.0, le=1.0, default=0.5)  # how much this axis matters


class ConflictResolutionRule(str, Enum):
    """When channel overrides and persona adjustments disagree, who wins."""
    CHANNEL_WINS = "channel_wins"
    PERSONA_WINS = "persona_wins"
    BLEND = "blend"


# ─── AWARENESS RULES ─────────────────────────────────────────────────────────

class AwarenessGenerationRules(BaseModel):
    """
    Controls what to lead with and what framing is appropriate
    for each stage of the buyer awareness ladder.
    """
    level: AwarenessLevel
    lead_with: str           # what the opening should focus on
    avoid_framing: str       # what NOT to assume the reader knows
    proof_type: str          # what kind of evidence lands best at this stage
    cta_ceiling: CTAIntensity  # max CTA aggression allowed at this stage


# Pre-defined — one rule set per awareness level.
# These are opinionated defaults; the Voice Card can override per brand.
AWARENESS_RULES: Dict[AwarenessLevel, AwarenessGenerationRules] = {
    AwarenessLevel.UNAWARE: AwarenessGenerationRules(
        level=AwarenessLevel.UNAWARE,
        lead_with="a relatable problem or observation — no brand mentions",
        avoid_framing="any assumption that they know the category exists",
        proof_type="social proof or storytelling — hard data too early loses them",
        cta_ceiling=CTAIntensity.SOFT,
    ),
    AwarenessLevel.PROBLEM_AWARE: AwarenessGenerationRules(
        level=AwarenessLevel.PROBLEM_AWARE,
        lead_with="the pain point — name it precisely, show you understand it",
        avoid_framing="solution pitches before the problem is fully validated",
        proof_type="empathy signals — quotes, scenarios, relatable struggle",
        cta_ceiling=CTAIntensity.SOFT,
    ),
    AwarenessLevel.SOLUTION_AWARE: AwarenessGenerationRules(
        level=AwarenessLevel.SOLUTION_AWARE,
        lead_with="why this type of solution works — category education",
        avoid_framing="brand-specific claims before category trust is established",
        proof_type="comparison, before/after, mechanism explanation",
        cta_ceiling=CTAIntensity.MEDIUM,
    ),
    AwarenessLevel.PRODUCT_AWARE: AwarenessGenerationRules(
        level=AwarenessLevel.PRODUCT_AWARE,
        lead_with="a specific differentiator — what makes this product the right choice",
        avoid_framing="re-explaining the category they already understand",
        proof_type="case studies, specific outcomes, feature proof",
        cta_ceiling=CTAIntensity.MEDIUM,
    ),
    AwarenessLevel.MOST_AWARE: AwarenessGenerationRules(
        level=AwarenessLevel.MOST_AWARE,
        lead_with="the offer — they know the brand, give them the reason to act now",
        avoid_framing="education they don't need — it reads as filler",
        proof_type="urgency signals, exclusive value, loyalty recognition",
        cta_ceiling=CTAIntensity.HARD,
    ),
}


# ─── VOCABULARY ENTRY ────────────────────────────────────────────────────────

class VocabularyEntry(BaseModel):
    term: str
    rule: VocabRule
    rationale: Optional[str] = None  # why this rule exists — useful for SME review


# ─── CTA PROFILE ─────────────────────────────────────────────────────────────

class CTAVariant(BaseModel):
    """A single CTA option for a specific context."""
    text: str
    intensity: CTAIntensity
    channel: Optional[Channel] = None        # None = applies to all channels
    awareness_level: Optional[AwarenessLevel] = None  # None = applies to all levels


class CTAProfile(BaseModel):
    """
    Holds all approved CTA variants and rules for selecting them.
    Prevents the model from improvising CTAs that don't match brand voice.
    """
    variants: List[CTAVariant]
    default_intensity: CTAIntensity = CTAIntensity.MEDIUM
    # Some brands never want hard CTAs — ceiling enforced here
    global_intensity_ceiling: CTAIntensity = CTAIntensity.HARD

    def select(
        self, channel: Channel, awareness_level: AwarenessLevel
    ) -> Optional[CTAVariant]:
        """
        Returns the best matching CTA variant.
        Priority: channel + awareness match > channel match > awareness match > default.
        Respects the ceiling from AWARENESS_RULES.
        """
        awareness_ceiling = AWARENESS_RULES[awareness_level].cta_ceiling
        intensity_order = [CTAIntensity.SOFT, CTAIntensity.MEDIUM, CTAIntensity.HARD]

        def within_ceiling(intensity: CTAIntensity) -> bool:
            return (
                intensity_order.index(intensity)
                <= min(
                    intensity_order.index(awareness_ceiling),
                    intensity_order.index(self.global_intensity_ceiling),
                )
            )

        eligible = [v for v in self.variants if within_ceiling(v.intensity)]

        # Exact match first
        for v in eligible:
            if v.channel == channel and v.awareness_level == awareness_level:
                return v
        # Channel match
        for v in eligible:
            if v.channel == channel:
                return v
        # Awareness match
        for v in eligible:
            if v.awareness_level == awareness_level:
                return v
        # First eligible
        return eligible[0] if eligible else None

    def to_prompt_instructions(
        self, channel: Channel, awareness_level: AwarenessLevel
    ) -> str:
        variant = self.select(channel, awareness_level)
        if not variant:
            return "CTA: include a natural call to action appropriate for the context."

        intensity_guidance = {
            CTAIntensity.SOFT: "Suggest, don't push. Make it easy to ignore.",
            CTAIntensity.MEDIUM: "Clear and direct, but not pressured.",
            CTAIntensity.HARD: "Urgent. Make the next step obvious and immediate.",
        }

        return "\n".join([
            "CTA:",
            f'  Use or adapt: "{variant.text}"',
            f"  Intensity: {intensity_guidance[variant.intensity]}",
        ])


# ─── VISUAL PROFILE ──────────────────────────────────────────────────────────

class VisualProfile(BaseModel):
    """
    Brand visual identity — used for image/video generation prompts
    and to ensure text references to visuals stay on-brand.
    Not injected into text generation prompts unless content references imagery.
    """
    primary_colors: List[str]           # hex codes
    secondary_colors: List[str]
    font_primary: Optional[str] = None
    font_secondary: Optional[str] = None
    imagery_style: Optional[str] = None  # e.g. "candid photography, natural light"
    imagery_avoid: List[str] = Field(default_factory=list)  # e.g. "stock photo handshakes"
    logo_usage_notes: Optional[str] = None

    def to_image_prompt_fragment(self) -> str:
        """Appended to image generation prompts to keep visuals on-brand."""
        parts = []
        if self.imagery_style:
            parts.append(f"Style: {self.imagery_style}.")
        if self.primary_colors:
            parts.append(f"Color palette: {', '.join(self.primary_colors)}.")
        if self.imagery_avoid:
            parts.append(f"Avoid: {', '.join(self.imagery_avoid)}.")
        return " ".join(parts)


# ─── GENERATION RECIPE ───────────────────────────────────────────────────────

class GenerationRecipe(BaseModel):
    """
    A recipe ties together the channel, persona, intent, and expected output
    for a specific content type. VoiceCard.build_prompt looks this up at runtime.

    One recipe per channel × persona combination (or per channel if no
    persona-specific variant exists — build_prompt falls back automatically).
    """
    channel: Channel
    persona_id: Optional[str] = None     # None = applies to all personas on this channel
    intent: ContentIntent
    funnel_stage: FunnelStage
    example_count: int = Field(default=3, ge=1, le=5)
    output_schema: Dict[str, str] = Field(
        default_factory=lambda: {
            "headline": "string — primary hook, ≤10 words",
            "body": "string — main content",
            "cta": "string — call to action",
            "hashtags": "list[string] — 3–5 relevant hashtags (omit for email/landing page)",
        }
    )

    class Config:
        # Recipes are matched by (channel, persona_id); allow duplicates
        # across different channels.
        frozen = False


# ─── TONE PROFILE ─────────────────────────────────────────────────────────────

class ToneProfile(BaseModel):
    base: List[ToneSetting]
    conflict_resolution: ConflictResolutionRule = ConflictResolutionRule.CHANNEL_WINS
    channel_overrides: Dict[Channel, Dict[ToneAxis, float]] = Field(default_factory=dict)
    on_brand_sentence: str
    off_brand_sentence: str

    def resolve_for_context(self, channel: Channel, persona: "Persona") -> Dict[ToneAxis, float]:
        base_map = {t.axis: t.position for t in self.base}
        channel_map = self.channel_overrides.get(channel, {})
        if self.conflict_resolution == ConflictResolutionRule.CHANNEL_WINS:
            return {**base_map, **channel_map}
        elif self.conflict_resolution == ConflictResolutionRule.PERSONA_WINS:
            persona_shifts = {}
            if persona.sophistication >= 4:
                persona_shifts[ToneAxis.FORMAL_CASUAL] = max(
                    0.0, base_map.get(ToneAxis.FORMAL_CASUAL, 0.5) - 0.2)
                persona_shifts[ToneAxis.PASSIVE_DIRECT] = min(
                    1.0, base_map.get(ToneAxis.PASSIVE_DIRECT, 0.5) + 0.2)
            return {**base_map, **channel_map, **persona_shifts}
        return base_map

    def to_prompt_instructions(self, resolved: Dict[ToneAxis, float]) -> str:
        top_two = sorted(self.base, key=lambda x: -x.weight)[:2]
        instructions = [
            self._axis_to_instruction(s.axis, resolved.get(s.axis, s.position))
            for s in top_two
        ]
        return "\n".join([
            "VOICE (match this, don't just follow the rules):",
            f'  ✓ Sound like this: "{self.on_brand_sentence}"',
            f'  ✗ Not like this: "{self.off_brand_sentence}"',
            "",
            "Two primary voice constraints (everything else is secondary):",
            *[f"  - {i}" for i in instructions],
        ])

    def _axis_to_instruction(self, axis: ToneAxis, position: float) -> str:
        instructions = {
            ToneAxis.FORMAL_CASUAL: [
                (0.0, 0.4, "Write formally. No contractions, no slang."),
                (0.4, 0.65, "Professional but human. Contractions are fine."),
                (0.65, 1.0, "Conversational. Write the way a smart friend talks."),
            ],
            ToneAxis.SERIOUS_PLAYFUL: [
                (0.0, 0.4, "Serious tone. Substance over personality."),
                (0.4, 0.65, "Mostly serious, occasional lightness."),
                (0.65, 1.0, "Playful. Wit and personality are expected."),
            ],
            ToneAxis.COLD_WARM: [
                (0.0, 0.4, "Factual and detached."),
                (0.4, 0.65, "Friendly. Show you understand the reader."),
                (0.65, 1.0, "Warm and empathetic. Make them feel seen."),
            ],
            ToneAxis.RESERVED_BOLD: [
                (0.0, 0.4, "Understated. Let facts lead."),
                (0.4, 0.65, "Confident but measured."),
                (0.65, 1.0, "Bold. Make strong claims. Command attention."),
            ],
            ToneAxis.GENERIC_SPECIFIC: [
                (0.0, 0.4, "Broad, relatable terms."),
                (0.4, 0.65, "Include concrete details where they strengthen."),
                (0.65, 1.0, "Hyper-specific. Real numbers, names, places. No vague claims."),
            ],
            ToneAxis.PASSIVE_DIRECT: [
                (0.0, 0.4, "Invite rather than direct."),
                (0.4, 0.65, "Clear but not commanding."),
                (0.65, 1.0, "Direct. Imperative voice. Tell them what to do."),
            ],
        }
        for low, high, text in instructions.get(axis, []):
            if low <= position < high or (high == 1.0 and position == 1.0):
                return text
        return ""


# ─── PERSONA ──────────────────────────────────────────────────────────────────

class ContentTypeProfile(BaseModel):
    intent: ContentIntent
    include_objections: bool
    include_triggers: bool
    include_aspirations: bool
    include_pain: bool

CONTENT_TYPE_PROFILES: Dict[ContentIntent, ContentTypeProfile] = {
    ContentIntent.EDUCATIONAL: ContentTypeProfile(
        intent=ContentIntent.EDUCATIONAL,
        include_objections=False, include_triggers=False,
        include_aspirations=False, include_pain=True
    ),
    ContentIntent.STORYTELLING: ContentTypeProfile(
        intent=ContentIntent.STORYTELLING,
        include_objections=False, include_triggers=True,
        include_aspirations=True, include_pain=True
    ),
    ContentIntent.CONVERSION: ContentTypeProfile(
        intent=ContentIntent.CONVERSION,
        include_objections=True, include_triggers=True,
        include_aspirations=True, include_pain=True
    ),
    ContentIntent.ENGAGEMENT: ContentTypeProfile(
        intent=ContentIntent.ENGAGEMENT,
        include_objections=False, include_triggers=True,
        include_aspirations=True, include_pain=False
    ),
    ContentIntent.TRUST_BUILDING: ContentTypeProfile(
        intent=ContentIntent.TRUST_BUILDING,
        include_objections=True, include_triggers=False,
        include_aspirations=False, include_pain=False
    ),
}

class Persona(BaseModel):
    id: str
    name: str
    awareness_level: AwarenessLevel
    sophistication: int = Field(ge=1, le=5)
    core_pain: str
    core_aspiration: str
    objections: List[str]
    triggers: List[str]
    preferred_channels: List[Channel]
    sample_message: str

    @property
    def generation_rules(self) -> AwarenessGenerationRules:
        return AWARENESS_RULES[self.awareness_level]

    def to_prompt_instructions(self, intent: ContentIntent) -> str:
        profile = CONTENT_TYPE_PROFILES[intent]
        rules = self.generation_rules

        complexity_map = {
            1: "Write at a 6th grade level. No jargon.",
            2: "Plain language. Define technical terms.",
            3: "Moderate terminology is fine.",
            4: "Industry language expected.",
            5: "Expert audience. Dense and precise.",
        }

        lines = [
            f"READER: {self.name}",
            f"  Language level: {complexity_map[self.sophistication]}",
            f"  Lead with: {rules.lead_with}",
        ]

        if profile.include_pain:
            lines.append(f"  Their pain: {self.core_pain}")
        if profile.include_aspirations:
            lines.append(f"  Their aspiration: {self.core_aspiration}")
        if profile.include_objections and self.objections:
            lines.append(f"  One objection to address: {self.objections[0]}")
        if profile.include_triggers and self.triggers:
            lines.append(f"  One trigger to activate: {self.triggers[0]}")

        return "\n".join(lines)


# ─── VOCABULARY ──────────────────────────────────────────────────────────────

class Vocabulary(BaseModel):
    entries: List[VocabularyEntry]
    semantic_off_limits: List[str]

    @property
    def never_terms(self) -> List[str]:
        return [e.term for e in self.entries if e.rule == VocabRule.NEVER]

    def to_prompt_instructions(self) -> str:
        never = self.never_terms
        prefer = [e.term for e in self.entries if e.rule == VocabRule.PREFER]
        off_limits = self.semantic_off_limits

        lines = ["VOCABULARY:"]
        if never:
            lines.append(f"  Hard ban (also ban synonyms and paraphrases): {', '.join(never)}")
        if prefer:
            lines.append(f"  Use naturally when relevant (don't force): {', '.join(prefer)}")
        if off_limits:
            lines.append("  Never imply (even indirectly):")
            lines += [f"    - {s}" for s in off_limits]
        return "\n".join(lines)

    def validate_hard(self, text: str) -> List[str]:
        text_lower = text.lower()
        return [
            f"Forbidden term: '{t}'"
            for t in self.never_terms if t.lower() in text_lower
        ]

    def build_semantic_validation_prompt(self, text: str) -> str:
        return f"""You are a brand compliance checker.

BANNED CONCEPTS (including synonyms and paraphrases):
{chr(10).join(f'  - {t}' for t in self.never_terms)}

BANNED IMPLICATIONS (must not be implied even indirectly):
{chr(10).join(f'  - {s}' for s in self.semantic_off_limits)}

TEXT TO CHECK:
{text}

Does this text use any banned terms, their synonyms, or imply any banned concepts?

Return JSON only:
{{
  "violations": ["list of specific violations found, empty if none"],
  "clean": true/false
}}"""


# ─── STYLE MECHANICS ─────────────────────────────────────────────────────────

class StyleMechanics(BaseModel):
    avg_sentence_length: ContentLength
    paragraph_max_sentences: int
    use_questions: bool
    use_em_dash: bool
    use_ellipsis: bool
    oxford_comma: bool
    capitalization_style: str
    bullet_point_policy: str
    spell_out_numbers_below: int
    length_targets: Dict[Channel, Tuple[int, int]]

    def to_prompt_instructions(self, channel: Channel) -> str:
        min_w, max_w = self.length_targets.get(channel, (50, 150))
        return "\n".join([
            "FORMAT:",
            f"  Length: {min_w}–{max_w} words.",
            f"  Bullet points: {self.bullet_point_policy}.",
            f"  Questions: {'allowed' if self.use_questions else 'no question marks.'}",
        ])

    def validate_output(self, text: str, channel: Channel) -> List[str]:
        violations = []
        words = len(text.split())
        min_w, max_w = self.length_targets.get(channel, (50, 150))

        if words < min_w:
            violations.append(f"Too short: {words} words (min {min_w})")
        if words > max_w:
            violations.append(f"Too long: {words} words (max {max_w})")
        if not self.use_em_dash and "—" in text:
            violations.append("Em dash used (policy: disabled)")
        if not self.use_ellipsis and "..." in text:
            violations.append("Ellipsis used (policy: disabled)")
        if not self.use_questions and "?" in text:
            violations.append("Question mark used (policy: disabled)")

        return violations


# ─── FIELD CONFIDENCE ────────────────────────────────────────────────────────

class FieldConfidence(BaseModel):
    field: str
    score: float = Field(ge=0.0, le=1.0)
    source: ConfidenceSource
    source_count: int

    SOURCE_WEIGHTS: ClassVar[Dict[ConfidenceSource, float]] = {
        ConfidenceSource.MANUAL_OVERRIDE: 1.0,
        ConfidenceSource.BRAND_DOCUMENT: 0.9,
        ConfidenceSource.PAST_POSTS: 0.75,
        ConfidenceSource.WEB_RESEARCH: 0.5,
        ConfidenceSource.DEFAULT: 0.2,
    }

    @property
    def effective_score(self) -> float:
        return self.score * self.SOURCE_WEIGHTS[self.source]

    @property
    def injection_mode(self) -> str:
        s = self.effective_score
        if s >= 0.72: return "instruct"
        if s >= 0.45: return "suggest"
        return "examples_only"


# ─── CONTENT EXAMPLE ─────────────────────────────────────────────────────────

class ContentExample(BaseModel):
    channel: Channel
    funnel_stage: FunnelStage
    intent: ContentIntent
    persona_id: Optional[str] = None
    content: str
    why_on_brand: str
    why_it_works: str

    def relevance_score(
        self, channel: Channel, intent: ContentIntent,
        funnel_stage: FunnelStage, persona_id: Optional[str]
    ) -> int:
        score = 0
        if self.channel == channel:            score += 4
        if self.intent == intent:              score += 3
        if self.funnel_stage == funnel_stage:  score += 2
        if self.persona_id == persona_id:      score += 1
        return score


def retrieve_diverse_examples(
    examples: List[ContentExample],
    channel: Channel,
    intent: ContentIntent,
    funnel_stage: FunnelStage,
    persona_id: Optional[str],
    n: int = 3
) -> List[ContentExample]:
    ranked = sorted(
        examples,
        key=lambda e: e.relevance_score(channel, intent, funnel_stage, persona_id),
        reverse=True
    )

    selected = []

    for ex in ranked:
        if len(selected) >= n:
            break
        if (ex.intent, ex.funnel_stage) not in {(e.intent, e.funnel_stage) for e in selected}:
            selected.append(ex)

    for ex in ranked:
        if len(selected) >= n:
            break
        if ex not in selected:
            selected.append(ex)

    return selected[:n]


# ─── VOICE CARD ──────────────────────────────────────────────────────────────

class VoiceCard(BaseModel):
    brand_name: str
    domain: str
    industry: str
    geo_presence: List[str]
    value_props: List[str]
    tone: ToneProfile
    style: StyleMechanics
    personas: List[Persona]
    vocabulary: Vocabulary
    cta: CTAProfile
    visual: VisualProfile
    examples: List[ContentExample]
    confidence: List[FieldConfidence]
    recipes: List[GenerationRecipe]
    version: int = 1
    created_at: datetime = Field(default_factory=datetime.utcnow)
    sources_used: List[str]

    def get_persona(self, persona_id: str) -> Persona:
        p = next((p for p in self.personas if p.id == persona_id), None)
        if not p:
            raise ValueError(f"Persona '{persona_id}' not found")
        return p

    def get_recipe(self, channel: Channel, persona_id: str) -> Optional[GenerationRecipe]:
        exact = next((r for r in self.recipes
                      if r.channel == channel and r.persona_id == persona_id), None)
        return exact or next((r for r in self.recipes if r.channel == channel), None)

    def field_confidence(self, field: str) -> FieldConfidence:
        return next(
            (c for c in self.confidence if c.field == field),
            FieldConfidence(
                field=field, score=0.5,
                source=ConfidenceSource.DEFAULT, source_count=0
            )
        )

    def build_prompt(
        self,
        channel: Channel,
        persona_id: str,
        task: str,
        geo_context: Optional[str] = None,
        avoid_topics: Optional[List[str]] = None,
    ) -> str:
        persona = self.get_persona(persona_id)
        recipe = self.get_recipe(channel, persona_id)
        if not recipe:
            raise ValueError(f"No recipe for channel={channel}")

        resolved_tone = self.tone.resolve_for_context(channel, persona)
        tone_confidence = self.field_confidence("tone")

        examples = retrieve_diverse_examples(
            self.examples, channel, recipe.intent,
            recipe.funnel_stage, persona_id, n=recipe.example_count
        )

        sections = []

        sections.append(
            f"You are writing for {self.brand_name}, a {self.industry} brand.\n"
            f"Your goal: write content that is persuasive AND unmistakably on-brand.\n"
            f"Match the voice of the examples below. Rules are secondary to that."
        )

        if examples:
            ex_block = "\n\n".join([
                f"EXAMPLE {i+1}:\n{e.content}\n→ Why it works: {e.why_it_works}"
                for i, e in enumerate(examples)
            ])
            sections.append(f"VOICE EXAMPLES (primary anchor — match this):\n{ex_block}")

        tone_mode = tone_confidence.injection_mode
        if tone_mode == "instruct":
            sections.append(self.tone.to_prompt_instructions(resolved_tone))
        elif tone_mode == "suggest":
            instr = self.tone.to_prompt_instructions(resolved_tone)
            sections.append(instr.replace("Write formally", "Lean slightly formal")
                              .replace("DO NOT", "Generally avoid"))

        sections.append(persona.to_prompt_instructions(recipe.intent))
        sections.append(self.style.to_prompt_instructions(channel))
        sections.append(self.vocabulary.to_prompt_instructions())
        sections.append(self.cta.to_prompt_instructions(channel, persona.awareness_level))

        if geo_context:
            sections.append(
                f"GEO: Content for {geo_context}. "
                f"Adapt cultural references and idioms naturally — don't force it."
            )

        if avoid_topics:
            sections.append(
                "DO NOT revisit these recent topics:\n"
                + "\n".join(f"  - {t}" for t in avoid_topics)
            )

        output_fields = "\n".join(f'  "{k}": {v}' for k, v in recipe.output_schema.items())
        sections.append(
            f"TASK: {task}\n\n"
            f"Return JSON only — no preamble:\n{{\n{output_fields}\n}}"
        )

        return "\n\n---\n\n".join(sections)

    def validate_output(self, text: str, channel: Channel) -> Dict[str, any]:
        hard_violations = (
            self.style.validate_output(text, channel)
            + self.vocabulary.validate_hard(text)
        )

        return {
            "passed_hard_checks": len(hard_violations) == 0,
            "hard_violations": hard_violations,
            "semantic_check_prompt": (
                self.vocabulary.build_semantic_validation_prompt(text)
                if len(hard_violations) == 0 else None
            )
        }


# ─── SMOKE TEST ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    vc = VoiceCard(
        brand_name="Lumio",
        domain="lumio.io",
        industry="B2B SaaS",
        geo_presence=["US", "UK"],
        value_props=["async collaboration", "no-meeting culture", "replaces standups"],
        tone=ToneProfile(
            base=[
                ToneSetting(axis=ToneAxis.FORMAL_CASUAL, position=0.7, weight=0.9),
                ToneSetting(axis=ToneAxis.RESERVED_BOLD, position=0.8, weight=0.8),
                ToneSetting(axis=ToneAxis.PASSIVE_DIRECT, position=0.75, weight=0.6),
            ],
            on_brand_sentence="Standups are theatre. Ship the update, skip the meeting.",
            off_brand_sentence="We're excited to share our innovative solution for modern teams.",
        ),
        style=StyleMechanics(
            avg_sentence_length=ContentLength.SHORT,
            paragraph_max_sentences=3,
            use_questions=True,
            use_em_dash=True,
            use_ellipsis=False,
            oxford_comma=True,
            capitalization_style="sentence case",
            bullet_point_policy="use sparingly — max 4 bullets, only when list is genuinely clearer",
            spell_out_numbers_below=10,
            length_targets={
                Channel.LINKEDIN: (80, 150),
                Channel.EMAIL: (120, 250),
                Channel.INSTAGRAM: (40, 80),
            }
        ),
        personas=[
            Persona(
                id="eng-lead",
                name="Engineering Lead",
                awareness_level=AwarenessLevel.PROBLEM_AWARE,
                sophistication=4,
                core_pain="Daily standups break deep work and produce no real signal",
                core_aspiration="A team that ships fast without constant synchronisation overhead",
                objections=["We've tried async before and it fell apart"],
                triggers=["wasted morning", "context switching", "interrupted flow state"],
                preferred_channels=[Channel.LINKEDIN, Channel.EMAIL],
                sample_message="I'm drowning in meetings that could've been a Slack message.",
            )
        ],
        vocabulary=Vocabulary(
            entries=[
                VocabularyEntry(term="revolutionary", rule=VocabRule.NEVER, rationale="overused, erodes trust"),
                VocabularyEntry(term="synergy", rule=VocabRule.NEVER, rationale="corporate jargon"),
                VocabularyEntry(term="async", rule=VocabRule.PREFER),
                VocabularyEntry(term="ship", rule=VocabRule.PREFER),
            ],
            semantic_off_limits=[
                "implying meetings are inherently good",
                "suggesting the product requires heavy onboarding",
            ]
        ),
        cta=CTAProfile(
            variants=[
                CTAVariant(text="See how it works →", intensity=CTAIntensity.SOFT),
                CTAVariant(text="Start your free trial", intensity=CTAIntensity.MEDIUM, channel=Channel.EMAIL),
                CTAVariant(text="Cut your standups. Try Lumio free.", intensity=CTAIntensity.HARD, channel=Channel.LINKEDIN, awareness_level=AwarenessLevel.PRODUCT_AWARE),
            ],
            default_intensity=CTAIntensity.MEDIUM,
        ),
        visual=VisualProfile(
            primary_colors=["#1A1A2E", "#E94560"],
            secondary_colors=["#F5F5F5", "#0F3460"],
            imagery_style="candid team shots, natural office light, no posed handshakes",
            imagery_avoid=["stock photo smiles", "generic laptop users", "boardroom shots"],
        ),
        examples=[
            ContentExample(
                channel=Channel.LINKEDIN,
                funnel_stage=FunnelStage.AWARENESS,
                intent=ContentIntent.ENGAGEMENT,
                content="Your 9am standup costs more than you think.\n\n6 engineers × 30 min = 3 hours of senior salary. Daily.\n\nThat's 60 hours a month. Gone.\n\nWhat did you actually ship because of it?",
                why_on_brand="Opens with a provocation, uses real numbers, ends with a challenge not a pitch.",
                why_it_works="Engineering leads feel this immediately — it quantifies a pain they've dismissed as minor.",
            )
        ],
        confidence=[
            FieldConfidence(field="tone", score=0.85, source=ConfidenceSource.PAST_POSTS, source_count=12),
            FieldConfidence(field="vocabulary", score=0.9, source=ConfidenceSource.BRAND_DOCUMENT, source_count=1),
        ],
        recipes=[
            GenerationRecipe(
                channel=Channel.LINKEDIN,
                intent=ContentIntent.ENGAGEMENT,
                funnel_stage=FunnelStage.AWARENESS,
                example_count=1,
                output_schema={
                    "hook": "string — opening line, stops the scroll",
                    "body": "string — 3–5 short paragraphs",
                    "cta": "string — closing line or question",
                }
            )
        ],
        sources_used=["lumio.io homepage", "lumio LinkedIn page", "5 founder posts"],
    )

    prompt = vc.build_prompt(
        channel=Channel.LINKEDIN,
        persona_id="eng-lead",
        task="Write a LinkedIn post about how async updates replace the daily standup.",
        geo_context="UK tech scene",
        avoid_topics=["remote work statistics", "post-COVID trends"],
    )

    print("=== GENERATED PROMPT ===\n")
    print(prompt)
    print("\n=== VALIDATION TEST ===\n")
    result = vc.validate_output(
        "This revolutionary synergy between async and standups will transform your team.",
        Channel.LINKEDIN
    )
    print(result)