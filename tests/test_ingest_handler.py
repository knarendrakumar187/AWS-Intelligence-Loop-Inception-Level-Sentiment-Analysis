"""
AWS Intelligence Loop - Inception Level Sentiment Analysis
Test Suite: ingest_handler

Tests cover:
    - Valid feedback ingestion (happy path)
    - CORS preflight (OPTIONS)
    - Input validation (missing / invalid fields)
    - Async Lambda invocation to sentiment handler
    - Error handling when downstream Lambda is unavailable
"""

import json
import os
import unittest
from unittest.mock import MagicMock, patch

# Point env vars at test resources before importing the handler
os.environ["SENTIMENT_HANDLER_ARN"] = "arn:aws:lambda:us-east-1:123456789012:function:TestSentiment"
os.environ["AWS_REGION"]            = "us-east-1"

from lambda.ingest_handler import handler, _validate_payload   # noqa: E402


# ─────────────────────────────────────────────────────────────────────────────
# Fixtures
# ─────────────────────────────────────────────────────────────────────────────

VALID_PAYLOAD = {
    "feedback_text": "The product quality exceeded my expectations!",
    "category":      "product",
    "user_id":       "user_abc123",
    "product_id":    "prod_xyz789",
}


def _make_event(body: dict | None = None, method: str = "POST") -> dict:
    return {
        "httpMethod":           method,
        "body":                 json.dumps(body or VALID_PAYLOAD),
        "requestContext":       {"identity": {"sourceIp": "203.0.113.1"}},
        "queryStringParameters": None,
    }


# ─────────────────────────────────────────────────────────────────────────────
# Validation tests
# ─────────────────────────────────────────────────────────────────────────────

class TestValidatePayload(unittest.TestCase):

    def test_valid_payload_returns_no_errors(self):
        errors = _validate_payload(VALID_PAYLOAD)
        self.assertEqual(errors, [])

    def test_missing_feedback_text(self):
        payload = {**VALID_PAYLOAD, "feedback_text": ""}
        errors  = _validate_payload(payload)
        self.assertTrue(any("feedback_text" in e for e in errors))

    def test_feedback_text_too_long(self):
        payload = {**VALID_PAYLOAD, "feedback_text": "x" * 2001}
        errors  = _validate_payload(payload)
        self.assertTrue(any("maximum" in e for e in errors))

    def test_invalid_category(self):
        payload = {**VALID_PAYLOAD, "category": "unknown_cat"}
        errors  = _validate_payload(payload)
        self.assertTrue(any("category" in e for e in errors))

    def test_missing_user_id(self):
        payload = {**VALID_PAYLOAD, "user_id": ""}
        errors  = _validate_payload(payload)
        self.assertTrue(any("user_id" in e for e in errors))

    def test_all_allowed_categories_pass(self):
        for cat in ("product", "service", "delivery", "support", "general"):
            with self.subTest(category=cat):
                errors = _validate_payload({**VALID_PAYLOAD, "category": cat})
                self.assertEqual(errors, [])


# ─────────────────────────────────────────────────────────────────────────────
# Handler tests
# ─────────────────────────────────────────────────────────────────────────────

class TestIngestHandler(unittest.TestCase):

    @patch("lambda.ingest_handler.lambda_client")
    def test_valid_request_returns_202(self, mock_lambda):
        mock_lambda.invoke.return_value = {"StatusCode": 202}
        event    = _make_event()
        response = handler(event, None)
        self.assertEqual(response["statusCode"], 202)

    @patch("lambda.ingest_handler.lambda_client")
    def test_response_contains_feedback_id(self, mock_lambda):
        mock_lambda.invoke.return_value = {"StatusCode": 202}
        event  = _make_event()
        body   = json.loads(handler(event, None)["body"])
        self.assertIn("feedback_id", body)
        self.assertTrue(len(body["feedback_id"]) > 0)

    @patch("lambda.ingest_handler.lambda_client")
    def test_sentiment_handler_invoked_async(self, mock_lambda):
        mock_lambda.invoke.return_value = {"StatusCode": 202}
        event = _make_event()
        handler(event, None)
        mock_lambda.invoke.assert_called_once()
        call_kwargs = mock_lambda.invoke.call_args[1]
        self.assertEqual(call_kwargs["InvocationType"], "Event")

    def test_invalid_json_body_returns_400(self):
        event = {
            "httpMethod": "POST",
            "body":       "NOT_JSON",
            "requestContext": {"identity": {"sourceIp": "0.0.0.0"}},
        }
        response = handler(event, None)
        self.assertEqual(response["statusCode"], 400)

    def test_missing_required_fields_returns_400(self):
        event    = _make_event(body={"feedback_text": "ok"})   # missing category + user_id
        response = handler(event, None)
        self.assertEqual(response["statusCode"], 400)

    def test_options_preflight_returns_200(self):
        event    = _make_event(method="OPTIONS")
        response = handler(event, None)
        self.assertEqual(response["statusCode"], 200)

    @patch("lambda.ingest_handler.lambda_client")
    def test_downstream_failure_does_not_break_202(self, mock_lambda):
        """Ingestion must succeed even if async invocation of sentiment handler fails."""
        mock_lambda.invoke.side_effect = Exception("Connection timeout")
        event    = _make_event()
        response = handler(event, None)
        # Still 202 – downstream is decoupled
        self.assertEqual(response["statusCode"], 202)

    def test_cors_headers_present(self):
        event   = _make_event(method="OPTIONS")
        headers = handler(event, None)["headers"]
        self.assertIn("Access-Control-Allow-Origin", headers)


# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    unittest.main()
