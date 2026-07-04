"""
AWS Intelligence Loop - Inception Level Sentiment Analysis
Lambda Function: Analytics & Reporting Handler

Purpose:
    Provides read-only REST endpoints for retrieving aggregated sentiment
    analytics from DynamoDB. Used by QuickSight custom SQL / dashboards
    and internal reporting tools.

Endpoints (via API Gateway)
---------------------------
GET /analytics/summary          – overall sentiment summary (last N days)
GET /analytics/category/{name}  – per-category breakdown
GET /analytics/trend            – daily sentiment trend (time-series)

Metrics (design targets):
    - Read latency  : < 100 ms p99 (DynamoDB on-demand)
    - Data freshness: near-real-time (records written by sentiment_handler)
"""

import json
import logging
import os
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import boto3
from boto3.dynamodb.conditions import Attr, Key

# ---------------------------------------------------------------------------
# Logger
# ---------------------------------------------------------------------------
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# ---------------------------------------------------------------------------
# AWS clients
# ---------------------------------------------------------------------------
_region           = os.environ.get("AWS_REGION", "us-east-1")
dynamodb_resource = boto3.resource("dynamodb", region_name=_region)

# ---------------------------------------------------------------------------
# Environment variables
# ---------------------------------------------------------------------------
DYNAMODB_TABLE_NAME = os.environ.get("DYNAMODB_TABLE_NAME", "SentimentFeedback")
DEFAULT_DAYS        = int(os.environ.get("DEFAULT_ANALYTICS_DAYS", "30"))


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _cors_headers() -> dict:
    return {
        "Access-Control-Allow-Origin":  "*",
        "Access-Control-Allow-Headers": "Content-Type",
        "Access-Control-Allow-Methods": "GET,OPTIONS",
    }


def _response(status_code: int, body) -> dict:
    return {
        "statusCode": status_code,
        "headers":    {**_cors_headers(), "Content-Type": "application/json"},
        "body":       json.dumps(body, default=str),
    }


def _decimal_to_float(obj):
    """Convert Decimal values returned by DynamoDB boto3 resource to float."""
    if isinstance(obj, Decimal):
        return float(obj)
    if isinstance(obj, dict):
        return {k: _decimal_to_float(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_decimal_to_float(i) for i in obj]
    return obj


def _scan_recent(days: int) -> list[dict]:
    """
    Scan DynamoDB for records received within the last ``days`` days.

    NOTE: For production at high volume, replace this with a GSI query on
    received_at or use an Athena query on the S3 data lake.
    """
    table      = dynamodb_resource.Table(DYNAMODB_TABLE_NAME)
    cutoff     = (datetime.now(tz=timezone.utc) - timedelta(days=days)).isoformat()
    items: list[dict] = []
    scan_kwargs = {
        "FilterExpression": Attr("received_at").gte(cutoff),
        "ProjectionExpression": (
            "feedback_id, category, sentiment_label, sentiment_score, "
            "received_at, analysed_at, confidence_positive, confidence_negative"
        ),
    }
    while True:
        response = table.scan(**scan_kwargs)
        items.extend(_decimal_to_float(item) for item in response.get("Items", []))
        last_key = response.get("LastEvaluatedKey")
        if not last_key:
            break
        scan_kwargs["ExclusiveStartKey"] = last_key

    return items


# ---------------------------------------------------------------------------
# Analytics calculations
# ---------------------------------------------------------------------------

def _compute_summary(items: list[dict]) -> dict:
    """Overall sentiment distribution and NPS-style score."""
    total = len(items)
    if total == 0:
        return {"total_records": 0, "message": "No data in the requested period."}

    counts = {"POSITIVE": 0, "NEGATIVE": 0, "NEUTRAL": 0, "MIXED": 0}
    score_sum = 0.0
    for item in items:
        label = item.get("sentiment_label", "NEUTRAL")
        counts[label] = counts.get(label, 0) + 1
        score_sum += item.get("sentiment_score", 0)

    avg_score = round(score_sum / total, 4)
    return {
        "total_records":        total,
        "sentiment_distribution": {k: {"count": v, "pct": round(v / total * 100, 2)}
                                    for k, v in counts.items()},
        "average_sentiment_score": avg_score,   # range: -1 (worst) → +1 (best)
        "positive_rate_pct":    round(counts["POSITIVE"] / total * 100, 2),
        "negative_rate_pct":    round(counts["NEGATIVE"] / total * 100, 2),
    }


def _compute_category_breakdown(items: list[dict], category: str | None = None) -> dict:
    """Per-category sentiment breakdown; optionally filter to one category."""
    buckets: dict[str, dict] = {}
    for item in items:
        cat = item.get("category", "general")
        if category and cat != category:
            continue
        if cat not in buckets:
            buckets[cat] = {"POSITIVE": 0, "NEGATIVE": 0, "NEUTRAL": 0, "MIXED": 0, "total": 0}
        label = item.get("sentiment_label", "NEUTRAL")
        buckets[cat][label] = buckets[cat].get(label, 0) + 1
        buckets[cat]["total"] += 1

    result = {}
    for cat, data in buckets.items():
        t = data["total"]
        result[cat] = {
            "total":          t,
            "positive_pct":   round(data["POSITIVE"] / t * 100, 2) if t else 0,
            "negative_pct":   round(data["NEGATIVE"] / t * 100, 2) if t else 0,
            "neutral_pct":    round(data["NEUTRAL"]  / t * 100, 2) if t else 0,
        }
    return result


def _compute_daily_trend(items: list[dict]) -> list[dict]:
    """
    Aggregate sentiment by calendar day.
    Returns a list sorted by date (ascending) for time-series charts.
    """
    daily: dict[str, dict] = {}
    for item in items:
        raw_date = item.get("received_at", "")[:10]   # YYYY-MM-DD
        if not raw_date:
            continue
        if raw_date not in daily:
            daily[raw_date] = {"date": raw_date, "POSITIVE": 0, "NEGATIVE": 0,
                                "NEUTRAL": 0, "MIXED": 0, "total": 0, "score_sum": 0.0}
        label = item.get("sentiment_label", "NEUTRAL")
        daily[raw_date][label] = daily[raw_date].get(label, 0) + 1
        daily[raw_date]["total"] += 1
        daily[raw_date]["score_sum"] += item.get("sentiment_score", 0)

    trend = []
    for day_data in sorted(daily.values(), key=lambda x: x["date"]):
        t = day_data["total"]
        trend.append({
            "date":             day_data["date"],
            "total":            t,
            "positive_count":   day_data["POSITIVE"],
            "negative_count":   day_data["NEGATIVE"],
            "neutral_count":    day_data["NEUTRAL"],
            "avg_score":        round(day_data["score_sum"] / t, 4) if t else 0,
        })
    return trend


# ---------------------------------------------------------------------------
# Lambda handler
# ---------------------------------------------------------------------------

def handler(event: dict, context) -> dict:  # noqa: ANN001
    """
    Entry point for the Analytics Handler Lambda.

    Route dispatch is based on the API Gateway resource path.
    """
    http_method = event.get("httpMethod", "GET").upper()
    path        = event.get("path", "/analytics/summary")
    qs          = event.get("queryStringParameters") or {}
    days        = int(qs.get("days", DEFAULT_DAYS))

    if http_method == "OPTIONS":
        return _response(200, {"message": "CORS preflight OK"})

    logger.info("Analytics request: method=%s path=%s days=%d", http_method, path, days)

    try:
        items = _scan_recent(days)
    except Exception as exc:  # noqa: BLE001
        logger.error("DynamoDB scan failed: %s", exc)
        return _response(500, {"error": "Failed to retrieve analytics data."})

    # ── Route dispatch ────────────────────────────────────────────────────
    if "/summary" in path:
        return _response(200, {"period_days": days, "summary": _compute_summary(items)})

    if "/trend" in path:
        return _response(200, {"period_days": days, "trend": _compute_daily_trend(items)})

    if "/category" in path:
        path_parts = path.rstrip("/").split("/")
        category   = path_parts[-1] if path_parts[-1] not in ("category", "analytics") else None
        return _response(
            200,
            {
                "period_days":          days,
                "category_breakdown":   _compute_category_breakdown(items, category),
            },
        )

    return _response(404, {"error": f"Unknown analytics path: {path}"})
