"""
engagement_model/predictor.py
------------------------------
Loads the trained engagement model pipeline and predicts the engagement
tier of a raw LinkedIn post draft.

Usage (module):
    from engagement_model.predictor import EngagementPredictor

    predictor = EngagementPredictor()
    result = predictor.predict("Your draft post text here...")
    print(result)

Usage (CLI):
    python predictor.py "Your draft post text here..."
    python predictor.py  # will prompt for input
"""

import sys
import pickle
import warnings
import textwrap
from pathlib import Path

import pandas as pd

# Suppress the sklearn feature-name warning (cosmetic LightGBM/sklearn mismatch)
warnings.filterwarnings("ignore", message="X does not have valid feature names")

# ─── Paths ────────────────────────────────────────────────────────────────────
BASE_DIR   = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "model" / "engagement_model.pkl"

# ─── Import feature extractor ─────────────────────────────────────────────────
# We import extract_features directly so predictor.py always uses
# identical logic to what was used during training — single source of truth.
sys.path.insert(0, str(BASE_DIR))
from features.extractor import extract_features, FEATURE_NAMES


# ─── Predictor class ──────────────────────────────────────────────────────────

class EngagementPredictor:
    """
    Loads the trained pipeline once and exposes a simple .predict() interface.

    Attributes:
        pipeline      : sklearn Pipeline (StandardScaler + LGBMClassifier)
        label_encoder : LabelEncoder mapping int → tier string
        feature_cols  : list of feature names the model was trained on
        metrics       : dict of training metrics stored at save time
    """

    TIER_LABELS = {
        "low":    "🔴 Low",
        "medium": "🟡 Medium",
        "high":   "🟢 High",
    }

    TIER_ADVICE = {
        "low": (
            "This post is predicted to underperform. Consider:\n"
            "  • Shorten sentences and improve readability (target Flesch score 60–80)\n"
            "  • Strengthen the opening line — add a question or bold claim\n"
            "  • Add whitespace: break long paragraphs into single lines\n"
            "  • Include a concrete number or specific data point\n"
            "  • End with a clear call-to-action"
        ),
        "medium": (
            "This post has average engagement potential. To push it higher:\n"
            "  • Tighten the hook — the first line needs to stop the scroll\n"
            "  • Consider adding a bullet list to improve scannability\n"
            "  • Reduce average sentence length for a punchier rhythm\n"
            "  • Add 1–2 relevant emojis if the tone allows"
        ),
        "high": (
            "This post is predicted to perform well. A few checks:\n"
            "  • Confirm the opening line is your strongest sentence\n"
            "  • Make sure there is a clear CTA at the end\n"
            "  • Double-check hashtags are relevant (3–5 max)"
        ),
    }

    def __init__(self, model_path: Path = MODEL_PATH):
        if not model_path.exists():
            raise FileNotFoundError(
                f"Model not found at: {model_path}\n"
                f"Run 'python training/train.py' first."
            )
        with open(model_path, "rb") as f:
            artefact = pickle.load(f)

        self.pipeline      = artefact["pipeline"]
        self.label_encoder = artefact["label_encoder"]
        self.feature_cols  = artefact["feature_cols"]
        self.metrics       = {
            "cv_f1_mean":    artefact.get("cv_f1_mean"),
            "test_accuracy": artefact.get("test_accuracy"),
            "test_f1_macro": artefact.get("test_f1_macro"),
        }

        # Sanity check: feature alignment
        if self.feature_cols != FEATURE_NAMES:
            raise RuntimeError(
                "Feature mismatch between model and extractor.\n"
                f"  Model expects : {self.feature_cols}\n"
                f"  Extractor has : {FEATURE_NAMES}\n"
                "Re-run training/train.py after any extractor changes."
            )

    def predict(self, post_text: str, verbose: bool = True) -> dict:
        """
        Predict the engagement tier of a raw post text string.

        Args:
            post_text : Raw LinkedIn post draft (string)
            verbose   : If True, prints a formatted report to stdout

        Returns:
            dict with keys:
                tier          - "low" | "medium" | "high"
                probabilities - {"low": float, "medium": float, "high": float}
                features      - dict of extracted feature values
                advice        - actionable improvement tips
        """
        if not isinstance(post_text, str) or not post_text.strip():
            raise ValueError("post_text must be a non-empty string.")

        # ── 1. Extract features ───────────────────────────────────────────────
        features = extract_features(post_text)
        X = pd.DataFrame([features])[self.feature_cols]

        # ── 2. Predict ────────────────────────────────────────────────────────
        pred_enc   = self.pipeline.predict(X)[0]
        proba_enc  = self.pipeline.predict_proba(X)[0]

        tier       = self.label_encoder.inverse_transform([pred_enc])[0]
        class_order = list(self.label_encoder.classes_)  # matches proba columns
        probs      = {cls: round(float(p), 4) for cls, p in zip(class_order, proba_enc)}

        result = {
            "tier":          tier,
            "probabilities": probs,
            "features":      features,
            "advice":        self.TIER_ADVICE[tier],
        }

        if verbose:
            self._print_report(post_text, result)

        return result

    def _print_report(self, post_text: str, result: dict):
        """Pretty-print a full prediction report to stdout."""
        width = 62
        tier  = result["tier"]
        probs = result["probabilities"]
        feats = result["features"]

        print(f"\n{'═' * width}")
        print(f"  ENGAGEMENT PREDICTION REPORT")
        print(f"{'═' * width}")

        # Post preview
        preview = textwrap.shorten(post_text.strip(), width=80, placeholder="…")
        print(f"\n  Post preview : {preview}")
        print(f"  Post length  : {feats['post_length']} chars")

        # Verdict
        print(f"\n  Predicted tier : {self.TIER_LABELS[tier]}")

        # Probability bar chart
        print(f"\n  Confidence breakdown:")
        for t in ["low", "medium", "high"]:
            p     = probs[t]
            bar   = "█" * int(p * 30)
            arrow = " ◄" if t == tier else ""
            print(f"    {t:<8}  {p:.1%}  {bar}{arrow}")

        # Key structural signals
        print(f"\n  Key structural signals:")
        signals = [
            ("Hook detected",         bool(feats["has_hook"]),               True),
            ("Storytelling opener",   bool(feats["has_storytelling_opener"]), True),
            ("Contains list",         bool(feats["has_list"]),                True),
            ("Call-to-action",        bool(feats["has_call_to_action"]),      True),
            ("Contains numbers",      bool(feats["contains_numbers"]),        True),
            ("Avg sentence length",   feats["avg_sentence_length"],           None),
            ("Flesch readability",    round(feats["flesch_reading_ease"], 1), None),
            ("Emoji count",           feats["emoji_count"],                   None),
            ("Hashtag count",         feats["hashtag_count"],                 None),
            ("Whitespace ratio",      f"{feats['whitespace_ratio']:.0%}",     None),
        ]
        for label, value, positive in signals:
            if isinstance(value, bool):
                icon = "✓" if value else "✗"
            else:
                icon = "→"
            print(f"    {icon}  {label:<26} {value}")

        # Advice
        print(f"\n  Recommendations:")
        for line in result["advice"].split("\n"):
            print(f"  {line}")

        print(f"\n{'═' * width}\n")


# ─── CLI entry point ──────────────────────────────────────────────────────────

def main():
    predictor = EngagementPredictor()

    if len(sys.argv) > 1:
        # Text passed as CLI argument
        post_text = " ".join(sys.argv[1:])
    else:
        # Interactive prompt
        print("Paste your LinkedIn post draft below.")
        print("When done, press Enter twice (or Ctrl+D on Mac/Linux):\n")
        lines = []
        try:
            while True:
                line = input()
                if line == "" and lines and lines[-1] == "":
                    break
                lines.append(line)
        except EOFError:
            pass
        post_text = "\n".join(lines).strip()

    if not post_text:
        print("No text provided. Exiting.")
        sys.exit(1)

    predictor.predict(post_text, verbose=True)


if __name__ == "__main__":
    main()