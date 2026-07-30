"""
AWS Intelligence Loop - Inception Level Sentiment Analysis
Test Suite: analytics_handler

Tests cover:
    - Summary / trend / category route dispatch
    - CORS preflight (OPTIONS)
    - Empty-data and unknown-path responses
    - Aggregation helpers (summary, category, daily trend)
"""

import json
import os
import unittest
from decimal import Decimal
from unittest.mock import patch

os.environ["DYNAMODB_TABLE_NAME"] = "TestSentimentFeedback"
os.environ["DEFAULT_ANALYTICS_DAYS"] = "30"
os.environ["AWS_REGION"] = "us-east-1"

from src.analytics_handler import (  # noqa: E402
    handler,
    _compute_summary,
    _compute_category_breakdown,
    _compute_daily_trend,
    _decimal_to_float,
)


SAMPLE_ITEMS = [
    {
        "feedback_id": "a1",
        "category": "product",
        "sentiment_label": "POSITIVE",
        "sentiment_score": 1,
        "received_at": "2025-06-15T10:00:00+00:00",
        "confidence_positive": 0.9,
        "confidence_negative": 0.05,
    },
    {
        "feedback_id": "a2",
        "category": "product",
        "sentiment_label": "NEGATIVE",
        "sentiment_score": -1,
        "received_at": "2025-06-15T11:00:00+00:00",
        "confidence_positive": 0.1,
        "confidence_negative": 0.8,
    },
    {
        "feedback_id": "a3",
        "category": "support",
        "sentiment_label": "NEUTRAL",
        "sentiment_score": 0,
        "received_at": "2025-06-16T09:00:00+00:00",
        "confidence_positive": 0.2,
        "confidence_negative": 0.2,
    },
]


def _make_event(path: str, method: str = "GET", days: str | None = "7") -> dict:
    return {
        "httpMethod": method,
        "path": path,
        "queryStringParameters": {"days": days} if days is not None else None,
    }


class TestDecimalToFloat(unittest.TestCase):

    def test_decimal_becomes_float(self):
        self.assertEqual(_decimal_to_float(Decimal("1.5")), 1.5)

    def test_nested_dict(self):
        result = _decimal_to_float({"n": Decimal("2"), "s": "ok"})
        self.assertEqual(result["n"], 2.0)
        self.assertEqual(result["s"], "ok")


class TestComputeHelpers(unittest.TestCase):

    def test_summary_counts(self):
        summary = _compute_summary(SAMPLE_ITEMS)
        self.assertEqual(summary["total_records"], 3)
        self.assertEqual(summary["sentiment_distribution"]["POSITIVE"]["count"], 1)
        self.assertEqual(summary["sentiment_distribution"]["NEGATIVE"]["count"], 1)

    def test_summary_empty(self):
        summary = _compute_summary([])
        self.assertEqual(summary["total_records"], 0)

    def test_category_filter(self):
        result = _compute_category_breakdown(SAMPLE_ITEMS, "product")
        self.assertIn("product", result)
        self.assertNotIn("support", result)
        self.assertEqual(result["product"]["total"], 2)

    def test_daily_trend_sorted(self):
        trend = _compute_daily_trend(SAMPLE_ITEMS)
        self.assertEqual(len(trend), 2)
        self.assertEqual(trend[0]["date"], "2025-06-15")
        self.assertEqual(trend[1]["date"], "2025-06-16")


class TestAnalyticsHandler(unittest.TestCase):

    @patch("src.analytics_handler._scan_recent", return_value=SAMPLE_ITEMS)
    def test_summary_route(self, _mock_scan):
        response = handler(_make_event("/analytics/summary"), None)
        self.assertEqual(response["statusCode"], 200)
        body = json.loads(response["body"])
        self.assertIn("summary", body)
        self.assertEqual(body["summary"]["total_records"], 3)

    @patch("src.analytics_handler._scan_recent", return_value=SAMPLE_ITEMS)
    def test_trend_route(self, _mock_scan):
        response = handler(_make_event("/analytics/trend"), None)
        self.assertEqual(response["statusCode"], 200)
        body = json.loads(response["body"])
        self.assertIn("trend", body)

    @patch("src.analytics_handler._scan_recent", return_value=SAMPLE_ITEMS)
    def test_category_route(self, _mock_scan):
        response = handler(_make_event("/analytics/category/product"), None)
        self.assertEqual(response["statusCode"], 200)
        body = json.loads(response["body"])
        self.assertIn("category_breakdown", body)
        self.assertIn("product", body["category_breakdown"])

    def test_options_preflight(self):
        response = handler(_make_event("/analytics/summary", method="OPTIONS"), None)
        self.assertEqual(response["statusCode"], 200)

    @patch("src.analytics_handler._scan_recent", return_value=SAMPLE_ITEMS)
    def test_unknown_path_returns_404(self, _mock_scan):
        response = handler(_make_event("/analytics/unknown"), None)
        self.assertEqual(response["statusCode"], 404)

    @patch("src.analytics_handler._scan_recent", side_effect=Exception("boom"))
    def test_scan_failure_returns_500(self, _mock_scan):
        response = handler(_make_event("/analytics/summary"), None)
        self.assertEqual(response["statusCode"], 500)


if __name__ == "__main__":
    unittest.main()
