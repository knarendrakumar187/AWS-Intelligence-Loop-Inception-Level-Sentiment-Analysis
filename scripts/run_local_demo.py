"""
AWS Intelligence Loop - Inception Level Sentiment Analysis
Utility: Local Pipeline Demo / Smoke Test

Run this script locally (without AWS credentials) to:
    1. Simulate the ingest_handler logic
    2. Mock Amazon Comprehend responses
    3. Show what a fully-enriched DynamoDB / S3 record looks like
    4. Print a sentiment summary report

Usage
-----
    python scripts/run_local_demo.py

No AWS credentials required – all AWS calls are mocked.
"""

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

# ── Sample feedback dataset ───────────────────────────────────────────────────
SAMPLE_FEEDBACK = [
    {"text": "Absolutely love this product! Fast delivery and great quality.", "category": "product",  "user_id": "user_001"},
    {"text": "The support team was unhelpful and slow to respond.",            "category": "support",  "user_id": "user_002"},
    {"text": "Packaging was damaged but the item was fine.",                   "category": "delivery", "user_id": "user_003"},
    {"text": "Average experience, nothing special.",                           "category": "general",  "user_id": "user_004"},
    {"text": "Best service I've ever received! Will definitely order again.",  "category": "service",  "user_id": "user_005"},
    {"text": "Product stopped working after two days. Very disappointed.",     "category": "product",  "user_id": "user_006"},
    {"text": "Delivery was a bit slow but the item was as described.",         "category": "delivery", "user_id": "user_007"},
    {"text": "Outstanding quality and competitive pricing!",                   "category": "product",  "user_id": "user_008"},
    {"text": "Could not reach customer support for three days.",               "category": "support",  "user_id": "user_009"},
    {"text": "The website was easy to navigate and checkout was smooth.",      "category": "service",  "user_id": "user_010"},
]

# ── Mock Comprehend responses (keyed by rough sentiment) ─────────────────────
_POS  = {"Sentiment": "POSITIVE", "SentimentScore": {"Positive": 0.97, "Negative": 0.01, "Neutral": 0.01, "Mixed": 0.01}}
_NEG  = {"Sentiment": "NEGATIVE", "SentimentScore": {"Positive": 0.02, "Negative": 0.95, "Neutral": 0.02, "Mixed": 0.01}}
_NEU  = {"Sentiment": "NEUTRAL",  "SentimentScore": {"Positive": 0.15, "Negative": 0.15, "Neutral": 0.65, "Mixed": 0.05}}

MOCK_SENTIMENTS = [_POS, _NEG, _NEU, _NEU, _POS, _NEG, _NEU, _POS, _NEG, _POS]

MOCK_PHRASES = {"KeyPhrases": [
    {"Text": "great quality",     "Score": 0.99},
    {"Text": "fast delivery",     "Score": 0.98},
    {"Text": "excellent service", "Score": 0.96},
]}

SENTIMENT_SCORE_MAP = {"POSITIVE": 1, "NEGATIVE": -1, "NEUTRAL": 0, "MIXED": 0}

BOLD  = "\033[1m"
GREEN = "\033[92m"
RED   = "\033[91m"
CYAN  = "\033[96m"
RESET = "\033[0m"
LINE  = "-" * 65


def _safe_print(text: str = "") -> None:
    """Print safely on Windows consoles that cannot encode box-drawing chars."""
    try:
        print(text)
    except UnicodeEncodeError:
        print(text.encode("ascii", errors="replace").decode("ascii"))


def _process_feedback(item: dict, sentiment_resp: dict, phrases_resp: dict) -> dict:
    label      = sentiment_resp["Sentiment"]
    scores     = sentiment_resp["SentimentScore"]
    key_phrases = [
        kp["Text"]
        for kp in phrases_resp.get("KeyPhrases", [])
        if kp.get("Score", 0) >= 0.90
    ]
    return {
        "feedback_id":        str(uuid.uuid4()),
        "feedback_text":      item["text"],
        "category":           item["category"],
        "user_id":            item["user_id"],
        "received_at":        datetime.now(tz=timezone.utc).isoformat(),
        "sentiment_label":    label,
        "sentiment_score":    SENTIMENT_SCORE_MAP[label],
        "confidence_positive": round(scores["Positive"], 4),
        "confidence_negative": round(scores["Negative"], 4),
        "confidence_neutral":  round(scores["Neutral"],  4),
        "key_phrases":         key_phrases,
        "analysed_at":         datetime.now(tz=timezone.utc).isoformat(),
    }


def _print_record(rec: dict, idx: int) -> None:
    label  = rec["sentiment_label"]
    colour = GREEN if label == "POSITIVE" else (RED if label == "NEGATIVE" else CYAN)
    _safe_print(f"\n  {BOLD}Record #{idx+1}{RESET}")
    _safe_print(f"  Text      : {rec['feedback_text'][:60]}...")
    _safe_print(f"  Category  : {rec['category']}")
    _safe_print(f"  Sentiment : {colour}{label}{RESET}  (score={rec['sentiment_score']:+d})")
    _safe_print(f"  Pos conf  : {rec['confidence_positive']:.2%}")
    _safe_print(f"  Key phrases: {', '.join(rec['key_phrases']) or 'none'}")


def _print_summary(records: list[dict]) -> None:
    counts  = {"POSITIVE": 0, "NEGATIVE": 0, "NEUTRAL": 0}
    total   = len(records)
    score_s = sum(r["sentiment_score"] for r in records)
    for r in records:
        counts[r["sentiment_label"]] = counts.get(r["sentiment_label"], 0) + 1

    _safe_print(f"\n{LINE}")
    _safe_print(f"{BOLD}  SENTIMENT SUMMARY  ({total} records){RESET}")
    _safe_print(LINE)
    for label, count in counts.items():
        bar = "#" * count
        _safe_print(f"  {label:<10} {bar:<12} {count:>2}  ({count/total*100:.0f}%)")
    _safe_print(f"\n  Avg Sentiment Score : {score_s/total:+.2f}  (range -1 -> +1)")
    _safe_print(f"  Positive Rate       : {counts['POSITIVE']/total*100:.0f}%")
    _safe_print(f"  Negative Rate       : {counts['NEGATIVE']/total*100:.0f}%")
    _safe_print(LINE)

    # Category breakdown
    cat_data: dict = {}
    for r in records:
        c = r["category"]
        if c not in cat_data:
            cat_data[c] = {"total": 0, "score_sum": 0}
        cat_data[c]["total"]     += 1
        cat_data[c]["score_sum"] += r["sentiment_score"]

    _safe_print(f"\n{BOLD}  CATEGORY BREAKDOWN{RESET}")
    for cat, d in sorted(cat_data.items()):
        avg = d["score_sum"] / d["total"]
        colour = GREEN if avg > 0 else (RED if avg < 0 else CYAN)
        _safe_print(f"  {cat:<12} n={d['total']}  avg_score={colour}{avg:+.2f}{RESET}")
    _safe_print(LINE)


def main():
    _safe_print(f"\n{LINE}")
    _safe_print(f"{BOLD}  AWS Intelligence Loop - Local Pipeline Demo{RESET}")
    _safe_print(f"  Processing {len(SAMPLE_FEEDBACK)} feedback records (mocked Comprehend)")
    _safe_print(LINE)

    records   = []

    for i, item in enumerate(SAMPLE_FEEDBACK):
        sent_resp   = MOCK_SENTIMENTS[i % len(MOCK_SENTIMENTS)]
        record      = _process_feedback(item, sent_resp, MOCK_PHRASES)
        records.append(record)
        _print_record(record, i)

    _print_summary(records)

    # Save enriched records to local JSON (simulates S3 write)
    out_path = Path(__file__).parent.parent / "docs" / "sample_enriched_output.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2, default=str)

    _safe_print(f"\n  [OK] Enriched output saved to: {out_path.relative_to(Path(__file__).parent.parent)}")
    _safe_print(f"  [OK] In production, each record is written to DynamoDB + S3\n")


if __name__ == "__main__":
    main()
