# 🧠 AWS Intelligence Loop — Inception Level Sentiment Analysis

> **Fully serverless feedback-processing pipeline** that ingests user feedback via REST API, analyzes sentiment using Amazon Comprehend, stores enriched data in DynamoDB & S3, and visualizes insights through Amazon QuickSight dashboards.

[![Python](https://img.shields.io/badge/Python-3.12-blue?logo=python)](https://python.org)
[![AWS Lambda](https://img.shields.io/badge/AWS-Lambda-orange?logo=awslambda)](https://aws.amazon.com/lambda/)
[![Amazon Comprehend](https://img.shields.io/badge/Amazon-Comprehend-green?logo=amazonaws)](https://aws.amazon.com/comprehend/)
[![DynamoDB](https://img.shields.io/badge/Amazon-DynamoDB-blue?logo=amazondynamodb)](https://aws.amazon.com/dynamodb/)
[![S3](https://img.shields.io/badge/Amazon-S3-red?logo=amazons3)](https://aws.amazon.com/s3/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## 📊 Design Targets (architecture goals)

| Metric | Target |
|--------|--------|
| Throughput | Designed for 10,000+ feedback records / day |
| API Response Latency (p99) | Target < 200 ms (async ingest pattern) |
| Sentiment engine | Amazon Comprehend (English) |
| Manual analysis reduction | Goal: replace spreadsheet review with automated NLP |
| DynamoDB Write Latency (p99) | Target < 50 ms |
| S3 PUT Latency (p99) | Target < 500 ms |
| Dashboard Categories Tracked | 5 (product, service, delivery, support, general) |
| Reporting | Near real-time via QuickSight + analytics API |
| Availability | Serverless (Lambda + DynamoDB on-demand) |
| Error handling | DLQ + CloudWatch alarms |

---

## 🏗️ Architecture

```
┌─────────────┐     POST /feedback      ┌──────────────────┐
│   Client /  │ ──────────────────────► │   API Gateway    │
│   Frontend  │                         └────────┬─────────┘
└─────────────┘                                  │
                                                 ▼
                                    ┌────────────────────────┐
                                    │   Lambda: ingest_handler│
                                    │  • Validates payload    │
                                    │  • Generates feedback_id│
                                    │  • Returns 202 in <200ms│
                                    └────────────┬───────────┘
                                                 │ Async Invoke
                                                 ▼
                                    ┌────────────────────────────┐
                                    │ Lambda: sentiment_handler   │
                                    │  • Amazon Comprehend        │
                                    │    DetectSentiment          │
                                    │    DetectKeyPhrases         │
                                    │  • Enriches record          │
                                    └──────┬──────────────┬───────┘
                                           │              │
                              ┌────────────▼───┐   ┌──────▼──────────┐
                              │   DynamoDB     │   │   Amazon S3     │
                              │ SentimentFeed- │   │ Data Lake       │
                              │ back Table     │   │ (date-partition)│
                              │ (GSI: category)│   └──────┬──────────┘
                              └────────────────┘          │
                                                          ▼
                                                 ┌────────────────┐
                                    GET /analytics│ Lambda:        │
                                    ◄─────────────│ analytics_     │
                                                  │ handler        │
                                                  └────────────────┘
                                                          │
                                                          ▼
                                                 ┌────────────────┐
                                                 │   Amazon       │
                                                 │   QuickSight   │
                                                 │   Dashboards   │
                                                 └────────────────┘
```

---

## 🛠️ Tech Stack

| Layer | Service / Tool |
|-------|----------------|
| **API** | Amazon API Gateway (REST) |
| **Compute** | AWS Lambda (Python 3.12) |
| **NLP / AI** | Amazon Comprehend (Sentiment + Key Phrases) |
| **Primary Store** | Amazon DynamoDB (On-Demand, GSI) |
| **Data Lake** | Amazon S3 (date-partitioned JSON) |
| **Visualization** | Amazon QuickSight (SPICE + Direct Query) |
| **IaC** | AWS SAM (CloudFormation) |
| **Monitoring** | Amazon CloudWatch (Alarms + Dashboards) |
| **Resilience** | SQS Dead-Letter Queue |

---

## 📁 Project Structure

```
aws-sentiment-pipeline/
├── src/
│   ├── ingest_handler.py       # API Gateway → feedback ingestion (validates + async invoke)
│   ├── sentiment_handler.py    # Comprehend analysis → DynamoDB + S3 write
│   └── analytics_handler.py    # Read-only analytics endpoints for dashboards
│
├── infrastructure/
│   └── template.yaml           # AWS SAM / CloudFormation (all resources defined here)
│
├── tests/
│   ├── conftest.py
│   ├── test_ingest_handler.py
│   ├── test_sentiment_handler.py
│   └── test_analytics_handler.py
│
├── scripts/
│   └── run_local_demo.py       # Local demo — no AWS credentials needed
│
├── docs/
│   └── sample_enriched_output.json  # Generated by local demo
│
├── requirements.txt            # Production dependencies
├── requirements-dev.txt        # Dev + test dependencies
└── README.md
```

---

## 🚀 Quick Start

### 1. Clone & Install

```bash
git clone https://github.com/knarendrakumar187/AWS-Intelligence-Loop-Inception-Level-Sentiment-Analysis.git
cd AWS-Intelligence-Loop-Inception-Level-Sentiment-Analysis

pip install -r requirements-dev.txt
```

### 2. Run Local Demo (No AWS Required)

```bash
python scripts/run_local_demo.py
```

Sample output:
```
─────────────────────────────────────────────────────────────
  AWS Intelligence Loop – Local Pipeline Demo
  Processing 10 feedback records (mocked Comprehend)
─────────────────────────────────────────────────────────────
  Record #1
  Text      : Absolutely love this product! Fast delivery…
  Category  : product
  Sentiment : POSITIVE  (score=+1)
  Pos conf  : 97.00%
  Key phrases: great quality, fast delivery, excellent service

  SENTIMENT SUMMARY  (10 records)
─────────────────────────────────────────────────────────────
  POSITIVE   ████████     5  (50%)
  NEGATIVE   ████         3  (30%)
  NEUTRAL    ██           2  (20%)

  Avg Sentiment Score : +0.20  (range −1 → +1)
  Positive Rate       : 50%
  Negative Rate       : 30%
```

### 3. Run Unit Tests

```bash
pytest tests/ -v --cov=lambda --cov-report=term-missing
```

### 4. Deploy to AWS (SAM)

```bash
# Build
sam build --template infrastructure/template.yaml

# Deploy (guided first time)
sam deploy --guided \
  --stack-name sentiment-pipeline-dev \
  --parameter-overrides Environment=dev

# Deploy to prod
sam deploy \
  --stack-name sentiment-pipeline-prod \
  --parameter-overrides Environment=prod
```

---

## 📡 API Reference

### POST `/feedback` — Submit Feedback

**Request Body:**
```json
{
  "feedback_text": "The delivery was fast and packaging was excellent!",
  "category":      "delivery",
  "user_id":       "user_abc123",
  "product_id":    "prod_xyz789"
}
```

**Allowed categories:** `product` · `service` · `delivery` · `support` · `general`

**Response (202 Accepted):**
```json
{
  "message":     "Feedback received and queued for analysis.",
  "feedback_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

---

### GET `/analytics/summary?days=30` — Overall Sentiment Summary

```json
{
  "period_days": 30,
  "summary": {
    "total_records": 8432,
    "sentiment_distribution": {
      "POSITIVE": {"count": 5280, "pct": 62.6},
      "NEGATIVE": {"count": 1350, "pct": 16.0},
      "NEUTRAL":  {"count": 1802, "pct": 21.4}
    },
    "average_sentiment_score": 0.465,
    "positive_rate_pct": 62.6,
    "negative_rate_pct": 16.0
  }
}
```

### GET `/analytics/trend?days=7` — Daily Trend

```json
{
  "trend": [
    {"date": "2025-06-10", "total": 312, "positive_count": 198, "avg_score": 0.55},
    {"date": "2025-06-11", "total": 287, "positive_count": 163, "avg_score": 0.43}
  ]
}
```

### GET `/analytics/category/product` — Per-Category Breakdown

```json
{
  "category_breakdown": {
    "product": {"total": 2100, "positive_pct": 70.2, "negative_pct": 12.1, "neutral_pct": 17.7}
  }
}
```

---

## 🗄️ DynamoDB Schema

| Attribute | Type | Description |
|-----------|------|-------------|
| `feedback_id` | String (PK) | UUID v4 — unique per record |
| `received_at` | String (SK) | ISO-8601 timestamp |
| `category` | String (GSI PK) | Feedback category |
| `feedback_text` | String | Original raw text |
| `user_id` | String | Submitting user |
| `sentiment_label` | String | POSITIVE / NEGATIVE / NEUTRAL / MIXED |
| `sentiment_score` | Number | +1 / 0 / -1 (numeric for KPIs) |
| `confidence_positive` | Number | Comprehend confidence 0–1 |
| `confidence_negative` | Number | Comprehend confidence 0–1 |
| `key_phrases` | List | Top-10 key phrases (confidence ≥ 90%) |
| `analysed_at` | String | Processing timestamp |
| `processing_version` | String | Lambda version tag |

**GSI:** `category-received_at-index` → enables per-category time-range queries without full-table scans.

---

## 📊 QuickSight Dashboard Setup

1. **Create a Data Source** → S3 (point to `s3://sentiment-feedback-datalake-<account>/feedback/`)
2. **Create a Manifest file** referencing the date-partitioned prefix
3. **Import to SPICE** for sub-second query performance
4. **Build Visuals:**
   - Donut chart — Sentiment distribution
   - Line chart — Daily sentiment trend (avg_score over time)
   - Bar chart — Category breakdown (positive vs. negative %)
   - KPI tiles — Total records, Positive Rate, Avg Score

---

## 📈 Resume Bullet Points

```
• Built a serverless feedback-processing pipeline on AWS (API Gateway, Lambda,
  Amazon Comprehend, DynamoDB, S3, QuickSight) using an async ingest pattern
  so the API can acknowledge feedback quickly while NLP runs in the background.

• Implemented AWS SAM (CloudFormation) infrastructure-as-code with least-privilege
  IAM, SQS dead-letter queue, CloudWatch alarms, DynamoDB GSI by category, and
  date-partitioned S3 storage for analytics.

• Added unit tests for ingest, sentiment, and analytics handlers, plus a local
  demo that mocks Comprehend so the pipeline can be demonstrated without live AWS.
```

---

## 🔒 Security

- **IAM least-privilege** — each Lambda has only the permissions it needs
- **S3 server-side encryption** — AES-256 at rest
- **DynamoDB Point-in-Time Recovery** — enabled for all environments
- **Dead-Letter Queue** — failed sentiment jobs are captured in SQS DLQ
- **CloudWatch Alarms** — error rate and DLQ depth monitored

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

---

<p align="center">
  Built with ❤️ using AWS Serverless · Python 3.12 · Amazon Comprehend
</p>
