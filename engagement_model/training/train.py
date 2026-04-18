"""
engagement_model/training/train.py
------------------------------------
Trains a classification model on features.csv to predict engagement_tier.
Outputs a trained pipeline to model/engagement_model.pkl.

Usage:
    python training/train.py

Dependencies:
    pip install scikit-learn lightgbm pandas numpy
"""

import pandas as pd
import numpy as np
import pickle
from pathlib import Path

from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score
from sklearn.preprocessing import LabelEncoder
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    classification_report,
    confusion_matrix,
)
import lightgbm as lgb

# ─── Paths ────────────────────────────────────────────────────────────────────
BASE_DIR    = Path(__file__).resolve().parent.parent
FEATURES_PATH = BASE_DIR / "data" / "processed" / "features.csv"
MODEL_DIR     = BASE_DIR / "model"
MODEL_PATH    = MODEL_DIR / "engagement_model.pkl"
MODEL_DIR.mkdir(parents=True, exist_ok=True)

# ─── Feature columns (must match extractor.py FEATURE_NAMES) ─────────────────
FEATURE_COLS = [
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

TARGET_COL = "engagement_tier"
TIER_ORDER = ["low", "medium", "high"]   # canonical order for display


# ─── Helpers ──────────────────────────────────────────────────────────────────

def print_section(title: str):
    width = 60
    print(f"\n{'─' * width}")
    print(f"  {title}")
    print(f"{'─' * width}")


def load_data() -> tuple[pd.DataFrame, pd.Series]:
    print(f"[train] Loading features from: {FEATURES_PATH}")
    df = pd.read_csv(FEATURES_PATH)

    missing = set(FEATURE_COLS + [TARGET_COL]) - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns in features.csv: {missing}")

    X = df[FEATURE_COLS]
    y = df[TARGET_COL]

    print(f"[train] Dataset shape: {X.shape}")
    print(f"[train] Class distribution:\n{y.value_counts().to_string()}")
    return X, y


def evaluate(model, X_test, y_test, label_encoder):
    """Print full evaluation metrics."""
    y_pred_enc  = model.predict(X_test)
    y_pred      = label_encoder.inverse_transform(y_pred_enc)
    y_test_orig = label_encoder.inverse_transform(y_test)

    acc     = accuracy_score(y_test_orig, y_pred)
    f1_mac  = f1_score(y_test_orig, y_pred, average="macro")
    f1_wei  = f1_score(y_test_orig, y_pred, average="weighted")

    print_section("Classification Report")
    print(classification_report(
        y_test_orig, y_pred,
        target_names=TIER_ORDER,
        digits=4
    ))

    print_section("Confusion Matrix  (rows=actual, cols=predicted)")
    cm = confusion_matrix(y_test_orig, y_pred, labels=TIER_ORDER)
    cm_df = pd.DataFrame(cm, index=TIER_ORDER, columns=TIER_ORDER)
    print(cm_df.to_string())

    print_section("Summary Metrics")
    print(f"  Accuracy          : {acc:.4f}")
    print(f"  Macro F1          : {f1_mac:.4f}")
    print(f"  Weighted F1       : {f1_wei:.4f}")

    return acc, f1_mac


def feature_importance_report(model, top_n: int = 15):
    """Print top-N features by LightGBM importance (gain)."""
    lgbm_step = model.named_steps["clf"]
    importances = lgbm_step.feature_importances_
    fi = pd.Series(importances, index=FEATURE_COLS).sort_values(ascending=False)

    print_section(f"Top {top_n} Features by Importance (gain)")
    for rank, (feat, score) in enumerate(fi.head(top_n).items(), 1):
        bar = "█" * int(score / fi.max() * 30)
        print(f"  {rank:>2}. {feat:<30}  {score:>8.1f}  {bar}")

    return fi


# ─── Main training pipeline ───────────────────────────────────────────────────

def run():
    # ── 1. Load ───────────────────────────────────────────────────────────────
    X, y_raw = load_data()

    # Encode string labels → integers (LightGBM requires numeric targets)
    le = LabelEncoder()
    le.classes_ = np.array(TIER_ORDER)   # fix canonical order before fitting
    y = le.fit_transform(y_raw)
    # Verify all classes were seen
    assert set(le.classes_) == set(y_raw.unique()), "Label mismatch"

    # ── 2. Train / test split (stratified to preserve class ratios) ───────────
    X_train, X_test, y_train, y_test = train_test_split(
        X, y,
        test_size=0.2,
        random_state=42,
        stratify=y,
    )
    print(f"\n[train] Train size: {len(X_train):,}  |  Test size: {len(X_test):,}")

    # ── 3. Build pipeline ─────────────────────────────────────────────────────
    # StandardScaler is included so the pipeline is drop-in ready for
    # predictor.py — LightGBM itself is scale-invariant but it costs nothing
    # and future model swaps (e.g. Logistic Regression) will benefit.
    lgbm_params = {
        "n_estimators":    500,
        "learning_rate":   0.05,
        "num_leaves":      31,
        "max_depth":       -1,          # unlimited; controlled by num_leaves
        "min_child_samples": 20,        # prevents overfitting on rare classes
        "subsample":       0.8,
        "colsample_bytree": 0.8,
        "reg_alpha":       0.1,         # L1 regularisation
        "reg_lambda":      0.1,         # L2 regularisation
        "class_weight":    "balanced",  # guards against any future imbalance
        "random_state":    42,
        "n_jobs":          -1,
        "verbose":         -1,
    }

    pipeline = Pipeline([
        ("scaler", StandardScaler()),
        ("clf",    lgb.LGBMClassifier(**lgbm_params)),
    ])

    # ── 4. Cross-validation (5-fold stratified) ───────────────────────────────
    print_section("5-Fold Stratified Cross-Validation")
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    cv_scores = cross_val_score(pipeline, X_train, y_train, cv=cv, scoring="f1_macro", n_jobs=-1)
    print(f"  Macro F1 per fold : {np.round(cv_scores, 4)}")
    print(f"  Mean ± Std        : {cv_scores.mean():.4f} ± {cv_scores.std():.4f}")

    # ── 5. Final fit on full training set ─────────────────────────────────────
    print_section("Training Final Model")
    pipeline.fit(X_train, y_train)
    print("  ✓ Model trained.")

    # ── 6. Evaluation on held-out test set ───────────────────────────────────
    acc, f1_mac = evaluate(pipeline, X_test, y_test, le)

    # ── 7. Feature importance ─────────────────────────────────────────────────
    fi = feature_importance_report(pipeline)

    # ── 8. Save pipeline + label encoder together ─────────────────────────────
    artefact = {
        "pipeline":      pipeline,       # StandardScaler + LGBMClassifier
        "label_encoder": le,             # maps int predictions → tier strings
        "feature_cols":  FEATURE_COLS,   # used by predictor.py to align input
        "cv_f1_mean":    cv_scores.mean(),
        "test_accuracy": acc,
        "test_f1_macro": f1_mac,
    }

    with open(MODEL_PATH, "wb") as f:
        pickle.dump(artefact, f)

    print_section("Saved")
    print(f"  Model artefact → {MODEL_PATH}")
    print(f"  Contents: pipeline, label_encoder, feature_cols, metrics")
    print(f"\n  CV Macro F1  : {cv_scores.mean():.4f}")
    print(f"  Test Accuracy: {acc:.4f}")
    print(f"  Test Macro F1: {f1_mac:.4f}")


if __name__ == "__main__":
    run()