"""
engagement_model/features/extractor.py
---------------------------------------
Transforms raw LinkedIn post text into structural NLP features
and writes the result to data/processed/features.csv.

Usage:
    python features/extractor.py

Dependencies:
    pip install textstat emoji pandas
"""

import re
import math
import pandas as pd
import emoji
import textstat
from pathlib import Path

# ─── Paths ────────────────────────────────────────────────────────────────────
BASE_DIR   = Path(__file__).resolve().parent.parent
RAW_PATH   = BASE_DIR / "data" / "raw"       / "linkedin_posts.csv"
OUT_PATH   = BASE_DIR / "data" / "processed" / "features.csv"
OUT_PATH.parent.mkdir(parents=True, exist_ok=True)


# ─── Individual feature extractors ────────────────────────────────────────────

def count_lines(text: str) -> int:
    """Total number of non-empty lines."""
    return sum(1 for line in text.splitlines() if line.strip())


def count_paragraphs(text: str) -> int:
    """
    Paragraphs = blocks of text separated by one or more blank lines.
    Single-line posts count as 1 paragraph.
    """
    blocks = re.split(r'\n\s*\n', text.strip())
    return sum(1 for b in blocks if b.strip())


def has_hook(text: str) -> int:
    """
    Binary flag: does the FIRST non-empty line contain a question mark
    or end with an exclamation mark? (Classic LinkedIn hook pattern.)
    """
    first_line = next(
        (line.strip() for line in text.splitlines() if line.strip()), ""
    )
    return int(bool(re.search(r'[?!]', first_line)))


def first_line_length(text: str) -> int:
    """Character length of the first non-empty line."""
    first_line = next(
        (line.strip() for line in text.splitlines() if line.strip()), ""
    )
    return len(first_line)


def count_emojis(text: str) -> int:
    """Total number of emoji characters."""
    return emoji.emoji_count(text)


def emoji_density(text: str) -> float:
    """Emojis per 100 characters (0 if text is empty)."""
    length = len(text)
    if length == 0:
        return 0.0
    return round(count_emojis(text) / length * 100, 4)


def count_hashtags(text: str) -> int:
    """Number of #hashtag tokens."""
    return len(re.findall(r'#\w+', text))


def count_mentions(text: str) -> int:
    """Number of @mention tokens."""
    return len(re.findall(r'@\w+', text))


def count_urls(text: str) -> int:
    """Number of HTTP/HTTPS URLs."""
    return len(re.findall(r'https?://\S+', text))


def count_bullet_points(text: str) -> int:
    """
    Lines that start with a bullet-like character:
    -, *, •, ▪, ▸, ►, ✓, ✔, →, or a digit followed by . or )
    """
    pattern = re.compile(
        r'^\s*('
        r'[-*•▪▸►✓✔→]'          # symbol bullets
        r'|\d+[.)]\s?'          
        r')',
        re.MULTILINE
    )
    return len(pattern.findall(text))


def has_list(text: str) -> int:
    """Binary: does the post contain at least one bullet/numbered item?"""
    return int(count_bullet_points(text) > 0)


def count_sentences(text: str) -> int:
    """Approximate sentence count using punctuation boundaries."""
    # Split on . ! ? followed by whitespace or end-of-string
    sentences = re.split(r'(?<=[.!?])\s+', text.strip())
    return max(1, len([s for s in sentences if s.strip()]))


def avg_sentence_length(text: str) -> float:
    """Average words per sentence."""
    words = len(text.split())
    sents = count_sentences(text)
    return round(words / sents, 4) if sents else 0.0


def flesch_reading_ease(text: str) -> float:
    """
    Flesch Reading Ease score (0–100).
    Higher = easier to read. LinkedIn top posts typically score 60–80.
    Returns 0.0 if textstat can't compute (e.g. empty text).
    """
    try:
        return textstat.flesch_reading_ease(text)
    except Exception:
        return 0.0


def flesch_kincaid_grade(text: str) -> float:
    """
    Flesch-Kincaid Grade Level.
    Estimates US school grade needed to comprehend the text.
    """
    try:
        return textstat.flesch_kincaid_grade(text)
    except Exception:
        return 0.0


def capitalisation_ratio(text: str) -> float:
    """
    Ratio of FULLY UPPERCASE words to total words.
    Useful for detecting emphasis / shouting style.
    """
    words = text.split()
    if not words:
        return 0.0
    upper_words = [w for w in words if w.isupper() and len(w) > 1]
    return round(len(upper_words) / len(words), 4)


def has_call_to_action(text: str) -> int:
    """
    Binary: does the post contain common LinkedIn CTAs?
    Looks for phrases like 'comment below', 'share this', 'follow me',
    'dm me', 'click the link', 'what do you think', etc.
    """
    cta_pattern = re.compile(
        r'\b('
        r'comment\s+below|drop\s+a\s+comment|let\s+me\s+know|'
        r'share\s+this|share\s+if|repost\s+if|'
        r'follow\s+(me|us)|hit\s+follow|'
        r'dm\s+me|send\s+me\s+a\s+dm|'
        r'click\s+the\s+link|link\s+in\s+(bio|comments)|'
        r'what\s+do\s+you\s+think|thoughts\?|agree\?|'
        r'tag\s+(someone|a\s+friend)|'
        r'save\s+this\s+post'
        r')',
        re.IGNORECASE
    )
    return int(bool(cta_pattern.search(text)))


def has_storytelling_opener(text: str) -> int:
    """
    Binary: does the first line start with a first-person narrative
    pattern commonly used in high-engagement storytelling posts?
    e.g. "I was / I quit / I failed / 3 years ago / Last year…"
    """
    first_line = next(
        (line.strip() for line in text.splitlines() if line.strip()), ""
    )
    story_pattern = re.compile(
        r'^('
        r'I\s+(was|am|quit|got|left|started|built|failed|lost|joined|'
        r'used to|decided|realized|learned|remember)|'
        r'\d+\s+(years?|months?|weeks?)\s+ago|'
        r'(Last|This)\s+(year|month|week|Monday|Tuesday|Wednesday|'
        r'Thursday|Friday|January|February|March|April|May|June|'
        r'July|August|September|October|November|December)|'
        r'(True\s+story|Honest(ly)?|Real\s+talk|Unpopular\s+opinion)'
        r')',
        re.IGNORECASE
    )
    return int(bool(story_pattern.match(first_line)))


def whitespace_ratio(text: str) -> float:
    """
    Ratio of blank lines to total lines.
    LinkedIn posts with generous whitespace tend to be more readable.
    """
    all_lines   = text.splitlines()
    blank_lines = sum(1 for line in all_lines if not line.strip())
    total_lines = len(all_lines)
    if total_lines == 0:
        return 0.0
    return round(blank_lines / total_lines, 4)


def contains_numbers(text: str) -> int:
    """
    Binary: does the post contain standalone numbers?
    (e.g. "5 lessons", "$10k", "3x growth")
    Posts with concrete numbers often perform better.
    """
    return int(bool(re.search(r'\b\d+\b', text)))


def number_density(text: str) -> float:
    """Count of standalone numbers per 100 words."""
    words = text.split()
    if not words:
        return 0.0
    numbers = len(re.findall(r'\b\d+\b', text))
    return round(numbers / len(words) * 100, 4)


# ─── Master extraction function ───────────────────────────────────────────────

FEATURE_NAMES = [
    "post_length",
    "line_count",
    "paragraph_count",
    "whitespace_ratio",
    "has_hook",
    "first_line_length",
    "has_storytelling_opener",
    "sentence_count",
    "avg_sentence_length",
    "flesch_reading_ease",
    "flesch_kincaid_grade",
    "capitalisation_ratio",
    "emoji_count",
    "emoji_density",
    "hashtag_count",
    "mention_count",
    "url_count",
    "bullet_point_count",
    "has_list",
    "has_call_to_action",
    "contains_numbers",
    "number_density",
]


def extract_features(text: str) -> dict:
    """Extract all structural features from a single post text string."""
    if not isinstance(text, str):
        text = ""

    return {
        "post_length":              len(text),
        "line_count":               count_lines(text),
        "paragraph_count":          count_paragraphs(text),
        "whitespace_ratio":         whitespace_ratio(text),
        "has_hook":                 has_hook(text),
        "first_line_length":        first_line_length(text),
        "has_storytelling_opener":  has_storytelling_opener(text),
        "sentence_count":           count_sentences(text),
        "avg_sentence_length":      avg_sentence_length(text),
        "flesch_reading_ease":      flesch_reading_ease(text),
        "flesch_kincaid_grade":     flesch_kincaid_grade(text),
        "capitalisation_ratio":     capitalisation_ratio(text),
        "emoji_count":              count_emojis(text),
        "emoji_density":            emoji_density(text),
        "hashtag_count":            count_hashtags(text),
        "mention_count":            count_mentions(text),
        "url_count":                count_urls(text),
        "bullet_point_count":       count_bullet_points(text),
        "has_list":                 has_list(text),
        "has_call_to_action":       has_call_to_action(text),
        "contains_numbers":         contains_numbers(text),
        "number_density":           number_density(text),
    }


# ─── Engagement tier computation ──────────────────────────────────────────────

# Weights for raw_engagement score: comments are worth 3x (drive reach),
# reposts 2x (amplification signal), likes 1x (passive signal).
ENGAGEMENT_WEIGHTS = {"likes": 1, "comments": 3, "reposts_counter": 2}


def compute_engagement_tier(df: pd.DataFrame) -> pd.DataFrame:
    """
    Derives raw_engagement and engagement_tier from raw metric columns.
    Uses percentile-based binning so thresholds adapt to your dataset.

    Tier boundaries:
        low    → bottom 33rd percentile
        medium → 33rd–66th percentile
        high   → top 33rd percentile
    """
    # Fill any missing metric values with 0
    for col in ENGAGEMENT_WEIGHTS:
        if col not in df.columns:
            raise ValueError(
                f"Expected metric column '{col}' not found. "
                f"Available columns: {df.columns.tolist()}"
            )
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    # Weighted engagement score
    df["raw_engagement"] = sum(
        df[col] * weight for col, weight in ENGAGEMENT_WEIGHTS.items()
    )

    # Percentile-based tier boundaries
    p33 = df["raw_engagement"].quantile(0.33)
    p66 = df["raw_engagement"].quantile(0.66)

    print(f"[extractor] Engagement score percentiles — p33: {p33:.1f}, p66: {p66:.1f}")
    print(f"[extractor] Score range: {df['raw_engagement'].min():.1f} – {df['raw_engagement'].max():.1f}")

    def assign_tier(score):
        if score <= p33:
            return "low"
        elif score <= p66:
            return "medium"
        else:
            return "high"

    df["engagement_tier"] = df["raw_engagement"].apply(assign_tier)
    return df


# ─── Main pipeline ────────────────────────────────────────────────────────────

def run():
    print(f"[extractor] Reading raw data from: {RAW_PATH}")
    df = pd.read_csv(RAW_PATH)

    # Validate required columns exist
    required = {"post_text"}
    missing  = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns in CSV: {missing}")

    print(f"[extractor] {len(df):,} posts loaded.")

    # ── Step 1: derive engagement_tier if not already present ─────────────────
    if "engagement_tier" in df.columns:
        print("[extractor] engagement_tier column found — skipping computation.")
    else:
        print("[extractor] engagement_tier not found — computing from raw metrics...")
        df = compute_engagement_tier(df)

    # ── Step 2: drop rows with missing post_text or engagement_tier ───────────
    before = len(df)
    df.dropna(subset=["post_text", "engagement_tier"], inplace=True)
    df = df[df["post_text"].str.strip() != ""]
    if len(df) < before:
        print(f"[extractor] Dropped {before - len(df)} rows with null/empty text or tier.")

    # ── Step 3: extract structural features ───────────────────────────────────
    print(f"[extractor] Extracting features from {len(df):,} posts...")
    features_list = [extract_features(text) for text in df["post_text"]]
    features_df   = pd.DataFrame(features_list, columns=FEATURE_NAMES)

    # Attach target label (and raw_engagement for reference/debugging)
    features_df["raw_engagement"]  = df["raw_engagement"].values
    features_df["engagement_tier"] = df["engagement_tier"].values

    # ── Step 4: save ──────────────────────────────────────────────────────────
    features_df.to_csv(OUT_PATH, index=False)
    print(f"\n[extractor] ✓ Done. features.csv saved to: {OUT_PATH}")
    print(f"[extractor] Shape: {features_df.shape}")
    print(f"[extractor] Class distribution:\n{features_df['engagement_tier'].value_counts().to_string()}")
    print(f"\n[extractor] Feature preview:\n{features_df[FEATURE_NAMES].describe().round(2).to_string()}")


if __name__ == "__main__":
    run()