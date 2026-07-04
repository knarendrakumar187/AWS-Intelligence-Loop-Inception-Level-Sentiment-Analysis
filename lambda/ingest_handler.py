"""
AWS Intelligence Loop - Inception Level Sentiment Analysis
Lambda Function: Feedback Ingestion Handler

Purpose:
    Receives raw user feedback via API Gateway (POST /feedback),
    validates the payload, and enqueues it for asynchronous sentiment
    analysis by invoking the sentiment handler Lambda asynchronously.

Architecture Flow:
    Client → API Gateway → ingest_handler (this) → sentiment_handler (async)

Metrics (design targets):
    - Throughput  : 10,000+ feedback records / day
    - p99 latency : < 200 ms (API Gateway → Lambda response)
    - Error rate  : < 0.1 % (input-validation errors excluded)
"""

import json
import logging
import os
import uuid
from datetime import datetime, timezone

import boto3

# ---------------------------------------------------------------------------
# Logger
# ---------------------------------------------------------------------------
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# ---------------------------------------------------------------------------
# AWS clients (initialised outside handler for Lambda warm-start reuse)
# ---------------------------------------------------------------------------
lambda_client = boto3.client("lambda", region_name=os.environ.get("AWS_REGION", "us-east-1"))

# ---------------------------------------------------------------------------
# Environment variables (set in SAM template / Lambda console)
# ---------------------------------------------------------------------------
SENTIMENT_HANDLER_ARN = os.environ.get("SENTIMENT_HANDLER_ARN", "")
ALLOWED_CATEGORIES    = {"product", "service", "delivery", "support", "general"}
MAX_FEEDBACK_LENGTH   = 2000   # characters


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _cors_headers() -> dict:
    """Return standard CORS headers."""
    return {
        "Access-Control-Allow-Origin":  "*",
        "Access-Control-Allow-Headers": "Content-Type,X-Amz-Date,Authorization",
        "Access-Control-Allow-Methods": "POST,OPTIONS",
    }


def _response(status_code: int, body: dict) -> dict:
    return {
        "statusCode": status_code,
        "headers":    {**_cors_headers(), "Content-Type": "application/json"},
        "body":       json.dumps(body),
    }


def _validate_payload(payload: dict) -> list[str]:
    """
    Validate incoming feedback payload.

    Required fields
    ---------------
    - feedback_text : str, 1–2000 characters
    - category      : str, one of ALLOWED_CATEGORIES
    - user_id       : str, non-empty

    Returns a list of error messages (empty → valid).
    """
    errors: list[str] = []

    # feedback_text
    text = payload.get("feedback_text", "")
    if not isinstance(text, str) or not text.strip():
        errors.append("'feedback_text' is required and must be a non-empty string.")
    elif len(text) > MAX_FEEDBACK_LENGTH:
        errors.append(
            f"'feedback_text' exceeds the maximum allowed length of {MAX_FEEDBACK_LENGTH} characters."
        )

    # category
    category = payload.get("category", "")
    if not isinstance(category, str) or category.lower() not in ALLOWED_CATEGORIES:
        errors.append(
            f"'category' is required and must be one of: {sorted(ALLOWED_CATEGORIES)}."
        )

    # user_id
    user_id = payload.get("user_id", "")
    if not isinstance(user_id, str) or not user_id.strip():
        errors.append("'user_id' is required and must be a non-empty string.")

    return errors


# ---------------------------------------------------------------------------
# Lambda handler
# ---------------------------------------------------------------------------

def handler(event: dict, context) -> dict:  # noqa: ANN001
    """
    Entry point for the Feedback Ingestion Lambda.

    Supported HTTP methods
    ----------------------
    OPTIONS : preflight CORS response
    POST    : ingest a new feedback record

    Expected POST body (JSON)
    -------------------------
    {
        "feedback_text": "The delivery was fast and packaging was excellent!",
        "category":      "delivery",
        "user_id":       "user_abc123",
        "product_id":    "prod_xyz789"   # optional
    }

    Successful response (202)
    -------------------------
    {
        "message":     "Feedback received and queued for analysis.",
        "feedback_id": "<uuid4>"
    }
    """
    http_method = event.get("httpMethod", "POST").upper()

    # ── CORS preflight ──────────────────────────────────────────────────────
    if http_method == "OPTIONS":
        return _response(200, {"message": "CORS preflight OK"})

    # ── Parse body ──────────────────────────────────────────────────────────
    try:
        body_raw = event.get("body") or "{}"
        payload: dict = json.loads(body_raw)
    except json.JSONDecodeError as exc:
        logger.warning("Invalid JSON body: %s", exc)
        return _response(400, {"error": "Request body must be valid JSON."})

    # ── Validate ────────────────────────────────────────────────────────────
    errors = _validate_payload(payload)
    if errors:
        logger.warning("Validation failed: %s", errors)
        return _response(400, {"errors": errors})

    # ── Build enriched record ───────────────────────────────────────────────
    feedback_id = str(uuid.uuid4())
    record = {
        "feedback_id":   feedback_id,
        "feedback_text": payload["feedback_text"].strip(),
        "category":      payload["category"].lower(),
        "user_id":       payload["user_id"].strip(),
        "product_id":    payload.get("product_id", "N/A"),
        "received_at":   datetime.now(tz=timezone.utc).isoformat(),
        "source_ip":     (
            event.get("requestContext", {})
                 .get("identity", {})
                 .get("sourceIp", "unknown")
        ),
    }

    logger.info("Ingested feedback_id=%s category=%s", feedback_id, record["category"])

    # ── Invoke sentiment handler asynchronously (Event) ────────────────────
    if SENTIMENT_HANDLER_ARN:
        try:
            lambda_client.invoke(
                FunctionName=SENTIMENT_HANDLER_ARN,
                InvocationType="Event",           # fire-and-forget
                Payload=json.dumps(record).encode(),
            )
            logger.info("Queued feedback_id=%s for sentiment analysis.", feedback_id)
        except Exception as exc:  # noqa: BLE001
            # Log but do NOT fail the ingestion – use DLQ for retries
            logger.error(
                "Failed to invoke sentiment handler for feedback_id=%s: %s",
                feedback_id,
                exc,
            )
    else:
        logger.warning(
            "SENTIMENT_HANDLER_ARN not set – skipping async invocation for feedback_id=%s",
            feedback_id,
        )

    # ── Respond immediately (202 Accepted) ─────────────────────────────────
    return _response(
        202,
        {
            "message":     "Feedback received and queued for analysis.",
            "feedback_id": feedback_id,
        },
    )
