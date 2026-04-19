"""
core/spymaster.py — Autonomous Competitor Content Arbitrage
───────────────────────────────────────────────────────────
Scrapes competitor websites, scores their content with the
Engagement Predictor, extracts the winning topic, and generates
a counter-post in YOUR brand voice designed to outperform it.

Usage:
    from core.spymaster import Spymaster

    spy = Spymaster(generator, predictor)
    result = spy.analyze_competitors(
        competitor_urls=["https://competitor1.com", "https://competitor2.com"],
        voice_card=my_vc,
        persona_id="default",
        language="English"
    )
"""

import os
import sys
import json
import logging
import re
from dataclasses import dataclass, field
from typing import List, Optional, Dict

from openai import OpenAI

# Ensure project root is on path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from voice_card.scraper import scrape_brand
from voice_card import VoiceCard, Channel

logger = logging.getLogger(__name__)

MIN_CHUNK_LENGTH = 40
TARGET_CHUNK_WORDS = 150  # approximate words per chunk


# ─── Data Classes ─────────────────────────────────────────────────────────────

@dataclass
class CompetitorPost:
    """A single chunk of competitor content ready for scoring."""
    text: str
    source_url: str
    competitor_name: str
    engagement_tier: str = "unknown"
    high_probability: float = 0.0
    probabilities: Dict = field(default_factory=dict)


@dataclass
class CompetitiveBrief:
    """Structured intelligence extracted from the top competitor post."""
    core_topic: str = ""
    emotional_angle: str = ""
    hook_strategy: str = ""
    key_phrases: List[str] = field(default_factory=list)
    why_it_works: str = ""


# ─── Spymaster Class ─────────────────────────────────────────────────────────

class Spymaster:
    """
    Autonomous Competitor Content Arbitrage Engine.

    Takes competitor URLs, finds their best content, understands WHY
    it works, and generates a counter-post using your brand voice.
    """

    def __init__(self, generator, predictor):
        """
        Args:
            generator: An instance of core.generator.ContentGenerator
            predictor: An instance of engagement_model.predictor.EngagementPredictor (or None)
        """
        self.generator = generator
        self.predictor = predictor
        self.openai_client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))

    # ─── Chunk 1: Competitor Content Harvester ────────────────────────────────

    def _harvest_competitor(self, url: str) -> List[CompetitorPost]:
        """
        Scrapes a competitor URL and splits the result into
        individual post-sized text chunks.
        """
        logger.info(f"[spymaster] Harvesting content from: {url}")

        try:
            result = scrape_brand(url, verbose=False)
        except Exception as e:
            logger.warning(f"[spymaster] Failed to scrape {url}: {e}")
            return []

        competitor_name = result.brand_name
        all_text = (result.brand_text or "") + "\n\n" + (result.past_posts or "")

        chunks = self._split_into_chunks(all_text)
        logger.info(f"[spymaster] {competitor_name}: {len(chunks)} chunks extracted")

        return [
            CompetitorPost(
                text=chunk,
                source_url=url,
                competitor_name=competitor_name,
            )
            for chunk in chunks
        ]

    def _split_into_chunks(self, text: str) -> List[str]:
        """
        Splits raw text into post-sized chunks by paragraph boundaries.
        Merges short paragraphs together to reach ~150 words per chunk.
        """
        # Split on double newlines (paragraph boundaries)
        raw_paragraphs = re.split(r'\n\s*\n', text.strip())
        raw_paragraphs = [p.strip() for p in raw_paragraphs if p.strip()]

        chunks = []
        current_chunk = []
        current_word_count = 0

        for para in raw_paragraphs:
            para_words = len(para.split())

            # If a single paragraph is already long enough, it's its own chunk
            if para_words >= TARGET_CHUNK_WORDS:
                # Flush any accumulated chunk first
                if current_chunk:
                    chunks.append("\n\n".join(current_chunk))
                    current_chunk = []
                    current_word_count = 0
                chunks.append(para)
                continue

            current_chunk.append(para)
            current_word_count += para_words

            if current_word_count >= TARGET_CHUNK_WORDS:
                chunks.append("\n\n".join(current_chunk))
                current_chunk = []
                current_word_count = 0

        # Flush remaining
        if current_chunk:
            chunks.append("\n\n".join(current_chunk))

        # Filter by minimum length
        return [c for c in chunks if len(c.strip()) >= MIN_CHUNK_LENGTH]

    # ─── Chunk 2: Engagement Ranking ──────────────────────────────────────────

    def _rank_by_engagement(self, posts: List[CompetitorPost]) -> List[CompetitorPost]:
        """
        Scores all competitor chunks with the EngagementPredictor
        and returns them sorted by highest 'high' probability.
        """
        if not self.predictor:
            logger.warning("[spymaster] No predictor available — returning unsorted.")
            return posts

        logger.info(f"[spymaster] Scoring {len(posts)} chunks with ML predictor...")

        for post in posts:
            try:
                result = self.predictor.predict(post.text, verbose=False)
                post.engagement_tier = result["tier"]
                post.probabilities = result["probabilities"]
                post.high_probability = result["probabilities"].get("high", 0.0)
            except Exception as e:
                logger.warning(f"[spymaster] Prediction failed for chunk: {e}")
                post.engagement_tier = "unknown"
                post.high_probability = 0.0

        # Sort descending by high probability
        posts.sort(key=lambda p: p.high_probability, reverse=True)

        top_3 = posts[:3]
        for i, p in enumerate(top_3):
            logger.info(
                f"[spymaster]   #{i+1}: {p.competitor_name} — "
                f"tier={p.engagement_tier}, high_prob={p.high_probability:.2%}, "
                f"len={len(p.text)} chars"
            )

        return posts

    # ─── Chunk 3: Topic & Angle Extraction ────────────────────────────────────

    def _extract_competitive_brief(self, top_post: CompetitorPost) -> CompetitiveBrief:
        """
        Uses a single LLM call to extract a structured Competitive Brief
        from the highest-scoring competitor post.
        """
        logger.info(f"[spymaster] Extracting competitive brief from top post ({top_post.competitor_name})...")

        prompt = f"""Analyze the following high-performing social media / marketing post from a competitor brand called "{top_post.competitor_name}".

Your job is to reverse-engineer WHY this post resonates with audiences.

POST TEXT:
---
{top_post.text}
---

Return a JSON object with exactly these keys:
{{
    "core_topic": "The main subject or theme of this post in 5-10 words",
    "emotional_angle": "The primary emotion or pain point this post targets",
    "hook_strategy": "How the post grabs attention in the opening (e.g., contrarian claim, question, story, statistic)",
    "key_phrases": ["list", "of", "3-5", "keywords", "that define this topic"],
    "why_it_works": "2-3 sentences explaining the structural and psychological reasons this post performs well"
}}

Return ONLY the JSON object, no other text."""

        try:
            response = self.openai_client.chat.completions.create(
                model="gpt-4o",
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"},
            )
            raw = response.choices[0].message.content
            data = json.loads(raw)

            return CompetitiveBrief(
                core_topic=data.get("core_topic", ""),
                emotional_angle=data.get("emotional_angle", ""),
                hook_strategy=data.get("hook_strategy", ""),
                key_phrases=data.get("key_phrases", []),
                why_it_works=data.get("why_it_works", ""),
            )
        except Exception as e:
            logger.error(f"[spymaster] Brief extraction failed: {e}")
            return CompetitiveBrief(core_topic="Unknown topic")

    # ─── Chunk 4: Counter-Programming Generation ──────────────────────────────

    def _generate_counter_post(
        self,
        brief: CompetitiveBrief,
        voice_card: VoiceCard,
        persona_id: str,
        language: str,
    ) -> Dict:
        """
        Uses the brand's VoiceCard + the Competitive Brief to generate
        a counter-post designed to outperform the competitor's content.
        """
        logger.info(f"[spymaster] Generating counter-post on topic: '{brief.core_topic}'")

        task = (
            f"Write a high-impact LinkedIn post about: {brief.core_topic}.\n\n"
            f"COMPETITIVE INTELLIGENCE:\n"
            f"A competitor post on this exact topic scored highly by using a "
            f"'{brief.hook_strategy}' approach with an emotional angle of "
            f"'{brief.emotional_angle}'.\n\n"
            f"YOUR MISSION: Write a BETTER post that:\n"
            f"1. Takes a fresh, differentiated angle on the same topic\n"
            f"2. Uses our brand's authentic voice (not the competitor's)\n"
            f"3. Opens with a stronger hook than '{brief.hook_strategy}'\n"
            f"4. Incorporates these keywords naturally: {', '.join(brief.key_phrases)}\n"
            f"5. Is structured for maximum engagement (short sentences, whitespace, clear CTA)\n\n"
            f"The competitor's approach worked because: {brief.why_it_works}\n"
            f"Beat them by doing it better, not by copying them."
        )

        context_brief = {
            "source": "spymaster_competitive_analysis",
            "core_topic": brief.core_topic,
            "emotional_angle": brief.emotional_angle,
            "hook_strategy": brief.hook_strategy,
            "key_phrases": brief.key_phrases,
            "why_competitor_works": brief.why_it_works,
        }

        result = self.generator.generate(
            voice_card=voice_card,
            channel=Channel.LINKEDIN,
            persona_id=persona_id,
            task=task,
            language=language,
            context_brief=context_brief,
        )

        # Score the counter-post with the predictor
        counter_text = result.get("content", "")
        counter_engagement = {
            "tier": "unknown",
            "probabilities": {},
            "advice": "",
        }

        if self.predictor and isinstance(counter_text, str) and counter_text.strip():
            try:
                pred = self.predictor.predict(counter_text, verbose=False)
                counter_engagement = {
                    "tier": pred["tier"],
                    "probabilities": pred["probabilities"],
                    "advice": pred.get("advice", ""),
                }
            except Exception as e:
                logger.warning(f"[spymaster] Counter-post scoring failed: {e}")

        return {
            "text": counter_text,
            "raw_generation": result,
            "engagement_tier": counter_engagement["tier"],
            "engagement_probability": counter_engagement["probabilities"].get("high", 0.0),
            "engagement_advice": counter_engagement["advice"],
        }

    # ─── Main Orchestrator ────────────────────────────────────────────────────

    def analyze_competitors(
        self,
        competitor_urls: List[str],
        voice_card: VoiceCard,
        persona_id: str,
        language: str = "English",
    ) -> Dict:
        """
        Full pipeline: Harvest → Rank → Extract Brief → Counter-Program.

        Args:
            competitor_urls: 1-3 competitor website URLs
            voice_card:      The user's own brand VoiceCard
            persona_id:      Target persona from the VoiceCard
            language:        Target language for the counter-post

        Returns:
            A complete analysis dict with competitor intel + counter-post
        """
        logger.info(f"[spymaster] Starting competitive analysis on {len(competitor_urls)} competitor(s)...")

        # ── Step 1: Harvest ───────────────────────────────────────────────────
        all_posts: List[CompetitorPost] = []
        for url in competitor_urls[:3]:  # Cap at 3
            posts = self._harvest_competitor(url.strip())
            all_posts.extend(posts)

        if not all_posts:
            logger.error("[spymaster] No content harvested from any competitor.")
            return {
                "error": "Could not scrape any content from the provided competitor URLs.",
                "competitors_analyzed": 0,
            }

        logger.info(f"[spymaster] Total chunks harvested: {len(all_posts)}")

        # ── Step 2: Rank ──────────────────────────────────────────────────────
        ranked = self._rank_by_engagement(all_posts)
        top_post = ranked[0]

        # ── Step 3: Extract Brief ─────────────────────────────────────────────
        brief = self._extract_competitive_brief(top_post)

        # ── Step 4: Counter-Program ───────────────────────────────────────────
        counter = self._generate_counter_post(brief, voice_card, persona_id, language)

        needs_review = counter["engagement_tier"] in ["low", "medium", "unknown"]

        return {
            "competitors_analyzed": len(competitor_urls),
            "chunks_scored": len(all_posts),
            "top_competitor_post": {
                "text": top_post.text,
                "source": top_post.source_url,
                "competitor_name": top_post.competitor_name,
                "engagement_tier": top_post.engagement_tier,
                "engagement_probability": top_post.high_probability,
            },
            "competitive_brief": {
                "core_topic": brief.core_topic,
                "emotional_angle": brief.emotional_angle,
                "hook_strategy": brief.hook_strategy,
                "key_phrases": brief.key_phrases,
                "why_it_works": brief.why_it_works,
            },
            "counter_post": counter,
            "needs_review": needs_review,
        }
