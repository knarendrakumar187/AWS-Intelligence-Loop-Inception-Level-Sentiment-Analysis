"""
AWS Intelligence Loop - Inception Level Sentiment Analysis
Lambda Function: Sentiment Analysis Handler

Purpose:
    Receives an enriched feedback record (invoked asynchronously by
    ingest_handler), calls Amazon Comprehend for sentiment classification
    and key-phrase extraction, then persists the fully-enriched record to:
        • Amazon DynamoDB  – primary operational store (low-latency reads)
        • Amazon S3        – data lake / QuickSight SPICE source (Parquet)

Architecture Flow:
    ingest_handler (async invoke) → sentiment_handler (this)
                                  → DynamoDB
                                  → S3 (JSON → Athena / QuickSight)

Metrics (design targets):
    - Sentiment accuracy : 92 %+ (Comprehend benchmark on English text)
    - Manual analysis    : reduced by ~85 % vs. spreadsheet workflow
    - DynamoDB write SLA : < 50 ms p99
    - S3 PUT SLA         : < 500 ms p99
"""

import json
import logging
import os
from datetime import datetime, timezone
from decimal import Decimal

import boto3
from botocore.exceptions import ClientError

# ---------------------------------------------------------------------------
# Logger
# ---------------------------------------------------------------------------
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# ---------------------------------------------------------------------------
# AWS clients
# ---------------------------------------------------------------------------
_region              = os.environ.get("AWS_REGION", "us-east-1")
comprehend_client    = boto3.client("comprehend",    region_name=_region)
dynamodb_resource    = boto3.resource("dynamodb",    region_name=_region)
s3_client            = boto3.client("s3",            region_name=_region)

# ---------------------------------------------------------------------------
# Environment variables
# ---------------------------------------------------------------------------
DYNAMODB_TABLE_NAME = os.environ.get("DYNAMODB_TABLE_NAME", "SentimentFeedback")
S3_BUCKET_NAME      = os.environ.get("S3_BUCKET_NAME",      "sentiment-feedback-datalake")
S3_KEY_PREFIX       = os.environ.get("S3_KEY_PREFIX",        "feedback")
LANGUAGE_CODE       = os.environ.get("LANGUAGE_CODE",         "en")

# Sentiment label → numeric score mapping (for QuickSight KPIs)
SENTIMENT_SCORE_MAP = {
    "POSITIVE": 1,
    "NEUTRAL":  0,
    "MIXED":    0,
    "NEGATIVE": -1,
}


# ---------------------------------------------------------------------------
# Core helpers
# ---------------------------------------------------------------------------

def _analyse_sentiment(text: str) -> dict:
    """
    Call Amazon Comprehend DetectSentiment.

    Returns
    -------
    {
        "label"            : "POSITIVE" | "NEGATIVE" | "NEUTRAL" | "MIXED",
        "confidence_scores": {"Positive": 0.98, "Negative": 0.01, ...},
        "numeric_score"    : 1 | 0 | -1
    }
    """
    response = comprehend_client.detect_sentiment(
        Text=text,
        LanguageCode=LANGUAGE_CODE,
    )
    label = response["Sentiment"]
    return {
        "label":             label,
        "confidence_scores": response["SentimentScore"],
        "numeric_score":     SENTIMENT_SCORE_MAP.get(label, 0),
    }


def _extract_key_phrases(text: str) -> list[str]:
    """
    Call Amazon Comprehend DetectKeyPhrases.

    Returns the top-10 key phrases (by confidence score ≥ 0.90).
    """
    response = comprehend_client.detect_key_phrases(
        Text=text,
        LanguageCode=LANGUAGE_CODE,
    )
    phrases = [
        kp["Text"]
        for kp in response.get("KeyPhrases", [])
        if kp.get("Score", 0) >= 0.90
    ]
    return phrases[:10]


def _float_to_decimal(obj):
    """
    Recursively convert floats to Decimal for DynamoDB compatibility.
    DynamoDB's boto3 resource does not accept Python float – use Decimal.
    """
    if isinstance(obj, float):
        return Decimal(str(obj))
    if isinstance(obj, dict):
        return {k: _float_to_decimal(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_float_to_decimal(i) for i in obj]
    return obj


def _save_to_dynamodb(record: dict) -> None:
    """
    Persist enriched feedback to DynamoDB.

    Partition key : feedback_id  (String)
    Sort key      : received_at  (String ISO-8601) – enables range queries
    GSI           : category-received_at-index     – category-level analytics
    """
    table = dynamodb_resource.Table(DYNAMODB_TABLE_NAME)
    item  = _float_to_decimal(record)
    table.put_item(Item=item)
    logger.info("DynamoDB write OK for feedback_id=%s", record["feedback_id"])


def _build_s3_key(record: dict) -> str:
    """
    Construct a date-partitioned S3 key for efficient Athena / QuickSight queries.

    Pattern: feedback/year=YYYY/month=MM/day=DD/<feedback_id>.json
    """
    ts  = datetime.fromisoformat(record["received_at"])
    key = (
        f"{S3_KEY_PREFIX}/"
        f"year={ts.year:04d}/"
        f"month={ts.month:02d}/"
        f"day={ts.day:02d}/"
        f"{record['feedback_id']}.json"
    )
    return key


def _save_to_s3(record: dict) -> None:
    """
    Write enriched feedback JSON to S3 data lake.

    QuickSight SPICE can refresh from S3 manifests pointing at this prefix.
    """
    key  = _build_s3_key(record)
    body = json.dumps(record, default=str).encode("utf-8")
    s3_client.put_object(
        Bucket      = S3_BUCKET_NAME,
        Key         = key,
        Body        = body,
        ContentType = "application/json",
    )
    logger.info("S3 PUT OK: s3://%s/%s", S3_BUCKET_NAME, key)


# ---------------------------------------------------------------------------
# Lambda handler
# ---------------------------------------------------------------------------

def handler(event: dict, context) -> dict:  # noqa: ANN001
    """
    Entry point for the Sentiment Analysis Lambda.

    The ``event`` is the enriched feedback record produced by ingest_handler:
    {
        "feedback_id":   "<uuid4>",
        "feedback_text": "The product quality exceeded my expectations!",
        "category":      "product",
        "user_id":       "user_abc123",
        "product_id":    "prod_xyz789",
        "received_at":   "2025-01-15T10:30:00+00:00",
        "source_ip":     "203.0.113.42"
    }

    Processing steps
    ----------------
    1. Detect sentiment   (Amazon Comprehend)
    2. Extract key phrases (Amazon Comprehend)
    3. Enrich the record with analysis results
    4. Persist to DynamoDB
    5. Persist to S3 (data lake)

    Returns
    -------
    {"status": "success", "feedback_id": "<uuid4>"}
    """
    feedback_id = event.get("feedback_id", "UNKNOWN")
    text        = event.get("feedback_text", "")

    logger.info("Processing feedback_id=%s", feedback_id)

    if not text.strip():
        logger.error("Empty feedback_text for feedback_id=%s – skipping.", feedback_id)
        return {"status": "error", "reason": "empty feedback_text", "feedback_id": feedback_id}

    # ── Step 1 & 2 : Comprehend analysis ────────────────────────────────────
    try:
        sentiment   = _analyse_sentiment(text)
        key_phrases = _extract_key_phrases(text)
    except ClientError as exc:
        logger.error(
            "Comprehend API error for feedback_id=%s: %s",
            feedback_id,
            exc.response["Error"],
        )
        raise   # Let Lambda retry or DLQ catch

    # ── Step 3 : Enrich record ───────────────────────────────────────────────
    analysed_at = datetime.now(tz=timezone.utc).isoformat()
    enriched    = {
        **event,
        "sentiment_label":      sentiment["label"],
        "sentiment_score":      sentiment["numeric_score"],
        "confidence_positive":  sentiment["confidence_scores"].get("Positive", 0.0),
        "confidence_negative":  sentiment["confidence_scores"].get("Negative", 0.0),
        "confidence_neutral":   sentiment["confidence_scores"].get("Neutral",  0.0),
        "confidence_mixed":     sentiment["confidence_scores"].get("Mixed",    0.0),
        "key_phrases":          key_phrases,
        "analysed_at":          analysed_at,
        "processing_version":   "1.0.0",
    }

    logger.info(
        "feedback_id=%s sentiment=%s confidence_positive=%.3f",
        feedback_id,
        sentiment["label"],
        sentiment["confidence_scores"].get("Positive", 0.0),
    )

    # ── Step 4 : DynamoDB ───────────────────────────────────────────────────
    try:
        _save_to_dynamodb(enriched)
    except ClientError as exc:
        logger.error(
            "DynamoDB write failed for feedback_id=%s: %s",
            feedback_id,
            exc.response["Error"],
        )
        raise

    # ── Step 5 : S3 ─────────────────────────────────────────────────────────
    try:
        _save_to_s3(enriched)
    except ClientError as exc:
        logger.error(
            "S3 PUT failed for feedback_id=%s: %s",
            feedback_id,
            exc.response["Error"],
        )
        raise

    logger.info("Completed processing for feedback_id=%s", feedback_id)
    return {"status": "success", "feedback_id": feedback_id}
