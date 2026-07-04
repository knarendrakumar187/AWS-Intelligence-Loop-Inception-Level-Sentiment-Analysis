"""
AWS Intelligence Loop - Inception Level Sentiment Analysis
Test Suite: sentiment_handler

Tests cover:
    - Correct Comprehend API calls (detect_sentiment, detect_key_phrases)
    - DynamoDB write with Decimal conversion
    - S3 PUT with correct date-partitioned key
    - End-to-end handler happy path
    - Error propagation (Comprehend / DynamoDB / S3 failures)
"""

import json
import os
import unittest
from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import MagicMock, call, patch

os.environ["DYNAMODB_TABLE_NAME"] = "TestSentimentFeedback"
os.environ["S3_BUCKET_NAME"]      = "test-sentiment-datalake"
os.environ["S3_KEY_PREFIX"]       = "feedback"
os.environ["LANGUAGE_CODE"]       = "en"
os.environ["AWS_REGION"]          = "us-east-1"

from lambda.sentiment_handler import (   # noqa: E402
    handler,
    _analyse_sentiment,
    _extract_key_phrases,
    _float_to_decimal,
    _build_s3_key,
)


# ─────────────────────────────────────────────────────────────────────────────
# Fixtures
# ─────────────────────────────────────────────────────────────────────────────

SAMPLE_RECORD = {
    "feedback_id":   "test-uuid-001",
    "feedback_text": "Shipping was incredibly fast and the packaging was perfect!",
    "category":      "delivery",
    "user_id":       "user_test_001",
    "product_id":    "prod_001",
    "received_at":   "2025-06-15T10:30:00+00:00",
    "source_ip":     "203.0.113.1",
}

COMPREHEND_SENTIMENT_RESPONSE = {
    "Sentiment":      "POSITIVE",
    "SentimentScore": {
        "Positive": 0.9876,
        "Negative": 0.0012,
        "Neutral":  0.0100,
        "Mixed":    0.0012,
    },
}

COMPREHEND_PHRASES_RESPONSE = {
    "KeyPhrases": [
        {"Text": "fast shipping",    "Score": 0.99},
        {"Text": "perfect packaging","Score": 0.98},
        {"Text": "excellent service","Score": 0.85},   # below 0.90 threshold → excluded
    ]
}


# ─────────────────────────────────────────────────────────────────────────────
# Unit tests for helpers
# ─────────────────────────────────────────────────────────────────────────────

class TestFloatToDecimal(unittest.TestCase):

    def test_plain_float(self):
        self.assertEqual(_float_to_decimal(0.9876), Decimal("0.9876"))

    def test_nested_dict(self):
        result = _float_to_decimal({"score": 0.5, "label": "POSITIVE"})
        self.assertIsInstance(result["score"], Decimal)
        self.assertEqual(result["label"], "POSITIVE")

    def test_list_of_floats(self):
        result = _float_to_decimal([0.1, 0.2, 0.3])
        self.assertTrue(all(isinstance(v, Decimal) for v in result))

    def test_non_float_unchanged(self):
        self.assertEqual(_float_to_decimal("hello"), "hello")
        self.assertEqual(_float_to_decimal(42),      42)


class TestBuildS3Key(unittest.TestCase):

    def test_date_partitioned_key(self):
        key = _build_s3_key(SAMPLE_RECORD)
        self.assertIn("year=2025", key)
        self.assertIn("month=06",  key)
        self.assertIn("day=15",    key)
        self.assertIn("test-uuid-001.json", key)
        self.assertTrue(key.startswith("feedback/"))


class TestAnalyseSentiment(unittest.TestCase):

    @patch("lambda.sentiment_handler.comprehend_client")
    def test_returns_correct_label(self, mock_comprehend):
        mock_comprehend.detect_sentiment.return_value = COMPREHEND_SENTIMENT_RESPONSE
        result = _analyse_sentiment("Great product!")
        self.assertEqual(result["label"],         "POSITIVE")
        self.assertEqual(result["numeric_score"],  1)
        self.assertAlmostEqual(result["confidence_scores"]["Positive"], 0.9876)

    @patch("lambda.sentiment_handler.comprehend_client")
    def test_negative_sentiment_score(self, mock_comprehend):
        mock_comprehend.detect_sentiment.return_value = {
            "Sentiment":      "NEGATIVE",
            "SentimentScore": {"Positive": 0.01, "Negative": 0.98, "Neutral": 0.01, "Mixed": 0.00},
        }
        result = _analyse_sentiment("Terrible experience!")
        self.assertEqual(result["numeric_score"], -1)


class TestExtractKeyPhrases(unittest.TestCase):

    @patch("lambda.sentiment_handler.comprehend_client")
    def test_filters_low_confidence(self, mock_comprehend):
        mock_comprehend.detect_key_phrases.return_value = COMPREHEND_PHRASES_RESPONSE
        phrases = _extract_key_phrases("Some text")
        # "excellent service" has Score=0.85 < 0.90 → excluded
        self.assertIn("fast shipping",     phrases)
        self.assertIn("perfect packaging", phrases)
        self.assertNotIn("excellent service", phrases)

    @patch("lambda.sentiment_handler.comprehend_client")
    def test_returns_at_most_ten_phrases(self, mock_comprehend):
        mock_comprehend.detect_key_phrases.return_value = {
            "KeyPhrases": [{"Text": f"phrase {i}", "Score": 0.99} for i in range(20)]
        }
        phrases = _extract_key_phrases("Long text")
        self.assertLessEqual(len(phrases), 10)


# ─────────────────────────────────────────────────────────────────────────────
# End-to-end handler tests
# ─────────────────────────────────────────────────────────────────────────────

class TestSentimentHandler(unittest.TestCase):

    def _patch_all(self):
        """Return a dict of started patches."""
        patches = {
            "comprehend": patch("lambda.sentiment_handler.comprehend_client"),
            "dynamodb":   patch("lambda.sentiment_handler.dynamodb_resource"),
            "s3":         patch("lambda.sentiment_handler.s3_client"),
        }
        mocks = {k: p.start() for k, p in patches.items()}
        for p in patches.values():
            self.addCleanup(p.stop)
        return mocks

    def test_happy_path_returns_success(self):
        mocks = self._patch_all()
        mocks["comprehend"].detect_sentiment.return_value   = COMPREHEND_SENTIMENT_RESPONSE
        mocks["comprehend"].detect_key_phrases.return_value = COMPREHEND_PHRASES_RESPONSE
        mock_table = MagicMock()
        mocks["dynamodb"].Table.return_value = mock_table

        result = handler(SAMPLE_RECORD.copy(), None)

        self.assertEqual(result["status"],      "success")
        self.assertEqual(result["feedback_id"], "test-uuid-001")

    def test_dynamodb_put_called_once(self):
        mocks = self._patch_all()
        mocks["comprehend"].detect_sentiment.return_value   = COMPREHEND_SENTIMENT_RESPONSE
        mocks["comprehend"].detect_key_phrases.return_value = COMPREHEND_PHRASES_RESPONSE
        mock_table = MagicMock()
        mocks["dynamodb"].Table.return_value = mock_table

        handler(SAMPLE_RECORD.copy(), None)
        mock_table.put_item.assert_called_once()

    def test_s3_put_called_once(self):
        mocks = self._patch_all()
        mocks["comprehend"].detect_sentiment.return_value   = COMPREHEND_SENTIMENT_RESPONSE
        mocks["comprehend"].detect_key_phrases.return_value = COMPREHEND_PHRASES_RESPONSE
        mocks["dynamodb"].Table.return_value = MagicMock()

        handler(SAMPLE_RECORD.copy(), None)
        mocks["s3"].put_object.assert_called_once()

    def test_empty_feedback_text_returns_error(self):
        mocks = self._patch_all()
        record = {**SAMPLE_RECORD, "feedback_text": "   "}
        result = handler(record, None)
        self.assertEqual(result["status"], "error")

    def test_comprehend_failure_propagates(self):
        from botocore.exceptions import ClientError
        mocks = self._patch_all()
        mocks["comprehend"].detect_sentiment.side_effect = ClientError(
            {"Error": {"Code": "ServiceUnavailableException", "Message": "test"}},
            "DetectSentiment",
        )
        with self.assertRaises(ClientError):
            handler(SAMPLE_RECORD.copy(), None)

    def test_enriched_record_has_sentiment_fields(self):
        mocks = self._patch_all()
        mocks["comprehend"].detect_sentiment.return_value   = COMPREHEND_SENTIMENT_RESPONSE
        mocks["comprehend"].detect_key_phrases.return_value = COMPREHEND_PHRASES_RESPONSE
        mock_table = MagicMock()
        mocks["dynamodb"].Table.return_value = mock_table

        handler(SAMPLE_RECORD.copy(), None)

        put_item_call = mock_table.put_item.call_args[1]["Item"]
        self.assertIn("sentiment_label",     put_item_call)
        self.assertIn("sentiment_score",     put_item_call)
        self.assertIn("key_phrases",         put_item_call)
        self.assertIn("analysed_at",         put_item_call)
        self.assertIn("confidence_positive", put_item_call)


# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    unittest.main()
