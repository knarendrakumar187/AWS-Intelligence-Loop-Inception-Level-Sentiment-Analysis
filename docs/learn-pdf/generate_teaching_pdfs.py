#!/usr/bin/env python3
"""
Generate beginner teaching PDFs for AWS Intelligence Loop project.
Volume 1: Intro, interview tips, root files, src handlers
Volume 2: Infrastructure, tests, scripts, revision, interview Q&A
"""

from __future__ import annotations

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch, cm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    PageBreak,
    Table,
    TableStyle,
    Preformatted,
    KeepTogether,
    ListFlowable,
    ListItem,
    HRFlowable,
)

OUT_DIR = Path(__file__).resolve().parent
PAGE_W, PAGE_H = A4

# Colors
NAVY = colors.HexColor("#0B3D5C")
TEAL = colors.HexColor("#0E7C7B")
ORANGE = colors.HexColor("#E07A3D")
CREAM = colors.HexColor("#FFF8F0")
LIGHT = colors.HexColor("#E8F4F3")
CODE_BG = colors.HexColor("#1E293B")
SOFT = colors.HexColor("#F1F5F9")
RED = colors.HexColor("#B91C1C")
GREEN = colors.HexColor("#15803D")


def make_styles():
    base = getSampleStyleSheet()
    styles = {
        "cover_title": ParagraphStyle(
            "cover_title", parent=base["Title"], fontSize=26, textColor=NAVY,
            alignment=TA_CENTER, spaceAfter=12, leading=32, fontName="Helvetica-Bold",
        ),
        "cover_sub": ParagraphStyle(
            "cover_sub", parent=base["Normal"], fontSize=14, textColor=TEAL,
            alignment=TA_CENTER, spaceAfter=8, leading=18,
        ),
        "h1": ParagraphStyle(
            "h1", parent=base["Heading1"], fontSize=18, textColor=NAVY,
            spaceBefore=16, spaceAfter=10, fontName="Helvetica-Bold",
        ),
        "h2": ParagraphStyle(
            "h2", parent=base["Heading2"], fontSize=14, textColor=TEAL,
            spaceBefore=12, spaceAfter=6, fontName="Helvetica-Bold",
        ),
        "h3": ParagraphStyle(
            "h3", parent=base["Heading3"], fontSize=12, textColor=ORANGE,
            spaceBefore=8, spaceAfter=4, fontName="Helvetica-Bold",
        ),
        "body": ParagraphStyle(
            "body", parent=base["Normal"], fontSize=10, leading=14,
            alignment=TA_JUSTIFY, spaceAfter=6, textColor=colors.HexColor("#1F2937"),
        ),
        "bullet": ParagraphStyle(
            "bullet", parent=base["Normal"], fontSize=10, leading=13,
            leftIndent=12, spaceAfter=3,
        ),
        "code": ParagraphStyle(
            "code", fontName="Courier", fontSize=8, leading=11,
            textColor=colors.HexColor("#E2E8F0"), backColor=CODE_BG,
            leftIndent=4, rightIndent=4, spaceBefore=4, spaceAfter=4,
        ),
        "quote": ParagraphStyle(
            "quote", parent=base["Normal"], fontSize=10, leading=14,
            textColor=NAVY, leftIndent=16, rightIndent=16, spaceBefore=6,
            spaceAfter=6, backColor=LIGHT, borderPadding=8,
        ),
        "analogy": ParagraphStyle(
            "analogy", parent=base["Normal"], fontSize=10, leading=13,
            textColor=GREEN, leftIndent=8, spaceBefore=4, spaceAfter=4,
        ),
        "warn": ParagraphStyle(
            "warn", parent=base["Normal"], fontSize=10, leading=13,
            textColor=RED, leftIndent=8, spaceBefore=4, spaceAfter=4,
        ),
        "toc": ParagraphStyle(
            "toc", parent=base["Normal"], fontSize=11, leading=16,
            textColor=NAVY, spaceAfter=4,
        ),
        "footer": ParagraphStyle(
            "footer", parent=base["Normal"], fontSize=8, textColor=colors.gray,
            alignment=TA_CENTER,
        ),
        "file_banner": ParagraphStyle(
            "file_banner", parent=base["Normal"], fontSize=11, textColor=colors.white,
            alignment=TA_CENTER, fontName="Helvetica-Bold",
        ),
        "small": ParagraphStyle(
            "small", parent=base["Normal"], fontSize=9, leading=12, spaceAfter=4,
        ),
    }
    return styles


def add_page_number(canvas, doc):
    canvas.saveState()
    page = canvas.getPageNumber()
    canvas.setFillColor(NAVY)
    canvas.setFont("Helvetica", 8)
    canvas.drawCentredString(PAGE_W / 2, 0.5 * inch, f"Page {page}")
    canvas.setStrokeColor(TEAL)
    canvas.setLineWidth(0.5)
    canvas.line(0.75 * inch, 0.7 * inch, PAGE_W - 0.75 * inch, 0.7 * inch)
    canvas.restoreState()


def hr():
    return HRFlowable(width="100%", thickness=1, color=TEAL, spaceBefore=6, spaceAfter=8)


def banner(text, styles, bg=NAVY):
    data = [[Paragraph(text, styles["file_banner"])]]
    t = Table(data, colWidths=[6.5 * inch])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("ROUNDEDCORNERS", [4, 4, 4, 4]),
    ]))
    return t


def info_box(title, lines, styles, border=TEAL, bg=LIGHT):
    content = [Paragraph(f"<b>{title}</b>", styles["h3"])]
    for line in lines:
        content.append(Paragraph(f"• {line}", styles["bullet"]))
    inner = content
    # wrap as a single column table for background
    cells = [[c] for c in inner]
    t = Table(cells, colWidths=[6.5 * inch])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg),
        ("BOX", (0, 0), (-1, -1), 1.5, border),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return t


def code_block(text, styles):
    # escape for Preformatted - use Preformatted with monospace
    p = Preformatted(text.rstrip()[:2000], styles["code"])
    t = Table([[p]], colWidths=[6.5 * inch])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), CODE_BG),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#334155")),
    ]))
    return t


def diagram(text, styles):
    p = Preformatted(text.rstrip(), ParagraphStyle(
        "diagram", fontName="Courier", fontSize=8, leading=10,
        textColor=NAVY, backColor=SOFT,
    ))
    t = Table([[p]], colWidths=[6.5 * inch])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), SOFT),
        ("BOX", (0, 0), (-1, -1), 1, TEAL),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    return t


def file_section(story, styles, path, purpose, used_by, when_runs, snippets,
                 analogies, delete_effect, memory, quiz, interview_qs):
    story.append(banner(f"FILE: {path}", styles, NAVY))
    story.append(Spacer(1, 8))
    story.append(Paragraph("Purpose", styles["h2"]))
    for p in purpose:
        story.append(Paragraph(p, styles["body"]))
    story.append(Paragraph("Where is it used?", styles["h2"]))
    for p in used_by:
        story.append(Paragraph(f"• {p}", styles["bullet"]))
    story.append(Paragraph("When does it run?", styles["h2"]))
    for p in when_runs:
        story.append(Paragraph(f"• {p}", styles["bullet"]))
    story.append(Paragraph("Code Breakdown", styles["h2"]))
    for title, code, lines in snippets:
        story.append(Paragraph(title, styles["h3"]))
        story.append(code_block(code, styles))
        for line in lines:
            story.append(Paragraph(line, styles["small"]))
    story.append(Paragraph("Real-life analogy", styles["h2"]))
    for a in analogies:
        story.append(Paragraph(f"Analogy: {a}", styles["analogy"]))
    story.append(Paragraph("What happens if we delete this?", styles["h2"]))
    for d in delete_effect:
        story.append(Paragraph(d, styles["warn"]))
    story.append(Paragraph("Memory Trick", styles["h2"]))
    story.append(Paragraph(memory, styles["body"]))
    story.append(Paragraph("Mini Quiz", styles["h2"]))
    for i, q in enumerate(quiz, 1):
        story.append(Paragraph(f"{i}. {q}", styles["bullet"]))
    story.append(Paragraph("Common Interview Questions", styles["h2"]))
    for q in interview_qs:
        story.append(Paragraph(f"• {q}", styles["bullet"]))
    story.append(Spacer(1, 10))
    story.append(hr())


# ─────────────────────────────────────────────────────────────────────────────
# VOLUME 1
# ─────────────────────────────────────────────────────────────────────────────

def build_volume1():
    styles = make_styles()
    path = OUT_DIR / "AWS_Intelligence_Loop_Beginner_Guide_Volume1.pdf"
    doc = SimpleDocTemplate(
        str(path), pagesize=A4,
        leftMargin=0.75 * inch, rightMargin=0.75 * inch,
        topMargin=0.7 * inch, bottomMargin=0.85 * inch,
        title="AWS Intelligence Loop – Beginner Guide Volume 1",
        author="Programming Teacher Guide",
    )
    story = []

    # Cover
    story.append(Spacer(1, 1.2 * inch))
    story.append(Paragraph("AWS Intelligence Loop", styles["cover_title"]))
    story.append(Paragraph("Inception Level Sentiment Analysis", styles["cover_sub"]))
    story.append(Spacer(1, 0.3 * inch))
    story.append(banner("BEGINNER TEACHING BOOK — VOLUME 1", styles, TEAL))
    story.append(Spacer(1, 0.25 * inch))
    story.append(Paragraph(
        "Explain every folder and every important line — like you are 11 years old",
        styles["cover_sub"],
    ))
    story.append(Spacer(1, 0.4 * inch))
    story.append(info_box("What this volume covers", [
        "What this project is (in kid language)",
        "How to talk about it in interviews (including: NOT only AWS Console)",
        "Full folder map and big-picture flow",
        "Root files: README, requirements, LICENSE, .gitignore",
        "src/ingest_handler.py and src/sentiment_handler.py line-by-line",
    ], styles))
    story.append(Spacer(1, 0.5 * inch))
    story.append(Paragraph(
        "Important: This is an AWS serverless Python project — "
        "there is no React website in this repo. The “front door” is an API.",
        styles["warn"],
    ))
    story.append(PageBreak())

    # TOC
    story.append(Paragraph("Table of Contents — Volume 1", styles["h1"]))
    toc = [
        "1. Hello! What is this project?",
        "2. Big secret for interviews: Code + IaC, not Console-only",
        "3. Complete execution flow (with arrows)",
        "4. Complete folder tree",
        "5. FILE: README.md",
        "6. FILE: requirements.txt & requirements-dev.txt",
        "7. FILE: LICENSE & .gitignore",
        "8. FOLDER: src/ — the brain of the app",
        "9. FILE: src/__init__.py",
        "10. FILE: src/ingest_handler.py (full)",
        "11. FILE: src/sentiment_handler.py (full)",
        "12. Volume 1 wrap-up + quiz",
    ]
    for t in toc:
        story.append(Paragraph(t, styles["toc"]))
    story.append(PageBreak())

    # Ch1
    story.append(Paragraph("1. Hello! What is this project?", styles["h1"]))
    story.append(Paragraph(
        "Imagine a toy shop. Customers write comments like "
        "“This toy is awesome!” or “This toy broke.” Reading thousands of comments "
        "by hand is slow. This project is a robot helper on Amazon’s cloud (AWS) "
        "that reads each comment, decides if it is happy/sad/neutral, saves it, "
        "and can show charts later.",
        styles["body"],
    ))
    story.append(Paragraph(
        "Sentiment = the feeling in the words (positive / negative / neutral).",
        styles["analogy"],
    ))
    story.append(info_box("Pieces of the robot", [
        "API Gateway = the front door that listens for messages",
        "Lambda = tiny robots that wake up, do one job, then sleep (cheap!)",
        "Amazon Comprehend = the AI that reads feelings in text",
        "DynamoDB = a super-fast notebook for each feedback",
        "S3 = a big storage closet (data lake) for analytics",
        "QuickSight = charts and dashboards",
        "SAM template = the blueprint that builds all of this from code",
    ], styles))
    story.append(PageBreak())

    # Ch2 Interview - CRITICAL user request
    story.append(Paragraph(
        "2. Big interview secret: You did NOT build this only in AWS Console",
        styles["h1"],
    ))
    story.append(Paragraph(
        "Many beginners click buttons in the AWS Console (the website UI for AWS). "
        "That is okay for learning, but companies want to see you can write CODE "
        "and Infrastructure as Code (IaC).",
        styles["body"],
    ))
    story.append(banner("SAY THIS IN INTERVIEWS", styles, ORANGE))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        "“I didn’t build this by only clicking around in the AWS Console. "
        "I defined the infrastructure in AWS SAM / CloudFormation "
        "(infrastructure/template.yaml), wrote the Lambda handlers in Python, "
        "and deployed with sam build / sam deploy. After testing, I deleted the "
        "stack/resources so I wouldn’t keep paying for idle AWS services. "
        "For demos I use the local script and unit tests, and I can redeploy if needed.”",
        styles["quote"],
    ))
    story.append(Paragraph("30-second version", styles["h2"]))
    story.append(Paragraph(
        "“This is a serverless CODE project, not a console-only project. "
        "Resources live in IaC, logic lives in Lambda handlers, and I tore down "
        "AWS after validation to control cost.”",
        styles["quote"],
    ))
    story.append(Paragraph("If they ask: Did you use the console?", styles["h2"]))
    story.append(Paragraph(
        "“Yes — mainly to check CloudWatch logs, verify DynamoDB/S3 writes, and "
        "clean up resources. The real source of truth is the code + SAM template "
        "on GitHub.”",
        styles["quote"],
    ))
    story.append(Paragraph("What NOT to say", styles["h2"]))
    for x in [
        "Don’t pretend the live AWS stack is still running if you deleted it.",
        "Don’t claim huge metrics you never measured (say “design targets”).",
        "Don’t say “I only clicked buttons in the console” — your repo proves code.",
    ]:
        story.append(Paragraph(f"• {x}", styles["warn"]))
    story.append(Paragraph("Proof you can show on your laptop", styles["h2"]))
    for x in [
        "GitHub repository",
        "infrastructure/template.yaml (IaC blueprint)",
        "python scripts/run_local_demo.py (no AWS bill)",
        "pytest tests/ -v  → 41 tests passing",
    ]:
        story.append(Paragraph(f"• {x}", styles["bullet"]))
    story.append(info_box("Console vs Code — kid analogy", [
        "Console clicking = building a LEGO castle by hand every time",
        "SAM template = a printed LEGO instruction booklet",
        "Anyone can rebuild the same castle from the booklet",
        "Deleting AWS resources = putting LEGOs back in the box to save space/money",
        "The booklet (GitHub) still exists, so you can rebuild anytime",
    ], styles, border=ORANGE, bg=CREAM))
    story.append(PageBreak())

    # Ch3 flow
    story.append(Paragraph("3. Complete execution flow", styles["h1"]))
    story.append(Paragraph(
        "There is no React webpage in this repo. A “user” (app, Postman, curl, "
        "or a future website) sends HTTP requests to API Gateway.",
        styles["body"],
    ))
    story.append(diagram("""
  Client / Postman / Website
            |
            |  POST /feedback   (JSON body)
            v
     Amazon API Gateway   <--- front door
            |
            v
   Lambda: ingest_handler
     - check JSON is valid
     - check required fields
     - make feedback_id (UUID)
     - return 202 Accepted FAST
            |
            |  async invoke (fire-and-forget)
            v
   Lambda: sentiment_handler
     - Amazon Comprehend DetectSentiment
     - Amazon Comprehend DetectKeyPhrases
     - write to DynamoDB
     - write JSON to S3 (date folders)
            |
            +-----> DynamoDB (fast lookups)
            |
            +-----> S3 data lake -----> QuickSight charts

  Later, for reports:
  Client --GET /analytics/summary--> API Gateway
            |
            v
   Lambda: analytics_handler --> reads DynamoDB --> JSON summary
""", styles))
    story.append(Paragraph(
        "Why two Lambdas? Like a restaurant: the waiter takes your order quickly "
        "(ingest), then the kitchen cooks slowly (sentiment). You don’t wait at "
        "the door forever.",
        styles["analogy"],
    ))
    story.append(PageBreak())

    # Ch4 tree
    story.append(Paragraph("4. Complete folder tree", styles["h1"]))
    story.append(diagram("""
aws/   (project root)
├── README.md                 # story of the project
├── LICENSE                   # MIT permission paper
├── .gitignore                # files Git should ignore
├── requirements.txt          # packages for AWS Lambdas
├── requirements-dev.txt      # packages for tests on your PC
├── src/                      # Lambda Python code (the brains)
│   ├── __init__.py
│   ├── ingest_handler.py
│   ├── sentiment_handler.py
│   └── analytics_handler.py
├── infrastructure/
│   └── template.yaml         # SAM blueprint (NOT console clicking)
├── tests/                    # unit tests (prove code works)
│   ├── conftest.py
│   ├── test_ingest_handler.py
│   ├── test_sentiment_handler.py
│   └── test_analytics_handler.py
├── scripts/
│   └── run_local_demo.py     # demo without AWS
└── docs/
    └── sample_enriched_output.json
""", styles))
    story.append(Paragraph(
        "Note: The handlers folder is named src/ (not lambda/) because "
        "lambda is a reserved word in Python and broke imports/tests.",
        styles["warn"],
    ))
    story.append(PageBreak())

    # README
    file_section(
        story, styles,
        path="README.md",
        purpose=[
            "The README is the front cover of your project book. "
            "Interviewers open this first. It explains architecture, how to run "
            "locally, how to deploy with SAM, and honest resume bullets.",
        ],
        used_by=["Humans on GitHub", "You during interviews", "Recruiters"],
        when_runs=["It does not run as code — it is documentation you read."],
        snippets=[
            ("Architecture section (idea)",
             "Client → API Gateway → ingest Lambda\n"
             "                 → sentiment Lambda → DynamoDB + S3\n"
             "GET /analytics → analytics Lambda",
             [
                 "• Shows the path of data with arrows.",
                 "• Helps you draw the system on a whiteboard.",
             ]),
            ("Design targets (honest wording)",
             "| Throughput | Designed for 10,000+ / day |\n"
             "| API p99    | Target < 200 ms (async)   |",
             [
                 "• These are GOALS of the design, not always measured live numbers.",
                 "• In interviews, say “design target” unless you measured CloudWatch.",
             ]),
        ],
        analogies=[
            "README = the instruction booklet + movie trailer for your project.",
        ],
        delete_effect=[
            "GitHub looks empty-brained. Interviewers struggle to understand your work.",
        ],
        memory="README = Read Me First.",
        quiz=[
            "Does README.md execute on AWS?",
            "Should you claim 92% accuracy if you never measured it?",
            "Where do you find how to run the local demo?",
        ],
        interview_qs=[
            "Walk me through your README architecture diagram.",
            "Which parts are design targets vs measured metrics?",
            "How does a new teammate deploy this from the README?",
        ],
    )
    story.append(PageBreak())

    # requirements
    file_section(
        story, styles,
        path="requirements.txt",
        purpose=[
            "Lists Python packages needed when the Lambda code talks to AWS. "
            "Like a grocery list for the robots.",
        ],
        used_by=["pip install", "SAM packaging / deployment environments"],
        when_runs=["When someone installs dependencies or builds the app."],
        snippets=[
            ("Full file",
             "boto3>=1.34.0\nbotocore>=1.34.0",
             [
                 "• boto3 = AWS SDK for Python (the remote control for AWS).",
                 "• botocore = lower-level engine that boto3 uses.",
                 "• >= means version 1.34.0 or newer is okay.",
             ]),
        ],
        analogies=[
            "boto3 is like a universal TV remote that can press buttons on DynamoDB, S3, Comprehend, Lambda.",
        ],
        delete_effect=[
            "Local tooling may still work if boto3 is installed globally, but the project no longer documents dependencies. Deploy/docs become unclear.",
        ],
        memory="boto3 = Button-to-AWS for Python.",
        quiz=["What does boto3 do?", "Why list versions?", "Is React in this file?"],
        interview_qs=[
            "Why use boto3 instead of raw HTTP calls to AWS?",
            "What is the difference between boto3 client and resource?",
        ],
    )

    file_section(
        story, styles,
        path="requirements-dev.txt",
        purpose=[
            "Extra packages only for YOUR computer: testing tools. "
            "Production Lambdas do not need pytest.",
        ],
        used_by=["Developers running pip install -r requirements-dev.txt"],
        when_runs=["When setting up a developer machine / CI tests."],
        snippets=[
            ("Dev extras",
             "pytest>=7.4.0\npytest-cov>=4.1.0\nmoto[comprehend,dynamodb,s3]>=5.0.0",
             [
                 "• pytest = runs unit tests and says pass/fail.",
                 "• pytest-cov = shows how much code tests covered.",
                 "• moto = fake AWS in memory so tests don’t cost money.",
             ]),
        ],
        analogies=[
            "Dev requirements = practice equipment in a gym. The real race (Lambda) doesn’t carry the gym weights.",
        ],
        delete_effect=["Harder for others (and you) to install the same test tools."],
        memory="dev = developer only.",
        quiz=["Does Lambda need pytest in production?", "What is moto?", "Why separate files?"],
        interview_qs=["How do you test AWS code without AWS credentials?"],
    )
    story.append(PageBreak())

    # LICENSE + gitignore
    file_section(
        story, styles,
        path="LICENSE",
        purpose=["MIT License paper: others may use/copy the code with attribution."],
        used_by=["GitHub license badge", "companies checking open-source rights"],
        when_runs=["Never executes — legal text."],
        snippets=[
            ("Idea",
             "Permission is hereby granted...\nTHE SOFTWARE IS PROVIDED \"AS IS\"...",
             ["• Free to use with conditions.", "• No warranty if something breaks."]),
        ],
        analogies=["LICENSE = a permission slip for sharing your homework."],
        delete_effect=["README said MIT but file missing looked incomplete (fixed)."],
        memory="LICENSE = legal yes.",
        quiz=["Is MIT restrictive?", "Does LICENSE run as code?"],
        interview_qs=["Why include a LICENSE in a portfolio project?"],
    )

    file_section(
        story, styles,
        path=".gitignore",
        purpose=[
            "Tells Git which files NOT to upload (secrets, caches, big PDFs, .venv).",
        ],
        used_by=["git add / git status"],
        when_runs=["Every time Git decides what to track."],
        snippets=[
            ("Important patterns",
             ".venv/\n.env\n.aws-sam/\n*.pdf\n__pycache__/",
             [
                 "• .env might hold secrets — never commit.",
                 "• .aws-sam is build output — regenerate with sam build.",
                 "• *.pdf keeps huge teaching PDFs out of the repo by default.",
             ]),
        ],
        analogies=[".gitignore = a do-not-pack list for your suitcase before travel (push)."],
        delete_effect=["You might accidentally commit secrets or junk files."],
        memory="ignore = don’t commit.",
        quiz=["Should .env be committed?", "What is __pycache__?"],
        interview_qs=["How do you keep AWS keys out of GitHub?"],
    )
    story.append(PageBreak())

    # src folder
    story.append(Paragraph("8. FOLDER: src/ — the brain", styles["h1"]))
    story.append(diagram("""
src/
  __init__.py              marks folder as a Python package
  ingest_handler.py        door greeter (fast)
  sentiment_handler.py     feeling detective + saver
  analytics_handler.py     report maker (Volume 2)
""", styles))
    story.append(Paragraph(
        "Why rename from lambda/ to src/? In Python, lambda is a special keyword "
        "(tiny anonymous functions). Naming a folder lambda made "
        "from lambda.ingest_handler break with SyntaxError. Interviewers like "
        "that you fixed this.",
        styles["body"],
    ))

    file_section(
        story, styles,
        path="src/__init__.py",
        purpose=["Marks src as a Python package so tests can import src.ingest_handler."],
        used_by=["Python import system", "pytest"],
        when_runs=["When Python imports anything from src."],
        snippets=[
            ("Contents",
             '"""AWS Intelligence Loop – Lambda handler package."""',
             ["• Can be empty; docstring is a nice label."]),
        ],
        analogies=["__init__.py = a name tag on a lunchbox saying “this is a set”."],
        delete_effect=["Imports may still work on modern Python as namespace packages, but packaging is clearer with it."],
        memory="init = initialize package.",
        quiz=["What does __init__.py signal?"],
        interview_qs=["What is a Python package?"],
    )
    story.append(PageBreak())

    # ingest_handler deep dive
    story.append(banner("DEEP DIVE: src/ingest_handler.py", styles, TEAL))
    story.append(Spacer(1, 8))
    story.append(Paragraph(
        "This file is the first Lambda. It greets the request, checks the homework "
        "(validation), gives a ticket number (feedback_id), asks the sentiment "
        "Lambda to work in the background, and answers 202 Accepted.",
        styles["body"],
    ))

    story.append(Paragraph("Imports explained one by one", styles["h2"]))
    imports = [
        ("import json", "Read/write JSON text (the language of APIs)."),
        ("import logging", "Write diary notes (CloudWatch logs)."),
        ("import os", "Read environment variables (settings from SAM)."),
        ("import uuid", "Make unique IDs like feedback_id."),
        ("from datetime import datetime, timezone", "Timestamps in UTC."),
        ("import boto3", "Talk to AWS (invoke another Lambda)."),
    ]
    for code, exp in imports:
        story.append(Paragraph(f"<b>{code}</b> — {exp}", styles["small"]))

    story.append(Paragraph("Top-level variables", styles["h2"]))
    story.append(code_block(
        'logger = logging.getLogger()\n'
        'logger.setLevel(logging.INFO)\n'
        'lambda_client = boto3.client("lambda", ...)\n'
        'SENTIMENT_HANDLER_ARN = os.environ.get("SENTIMENT_HANDLER_ARN", "")\n'
        'ALLOWED_CATEGORIES = {"product", "service", "delivery", "support", "general"}\n'
        'MAX_FEEDBACK_LENGTH = 2000',
        styles,
    ))
    for line in [
        "• logger = notebook for messages; INFO level = normal important notes.",
        "• lambda_client created OUTSIDE handler = reused on warm starts (faster/cheaper).",
        "• SENTIMENT_HANDLER_ARN = address of the second Lambda (set by SAM).",
        "• ALLOWED_CATEGORIES = only these 5 labels are accepted.",
        "• MAX_FEEDBACK_LENGTH = stop giant spam text.",
    ]:
        story.append(Paragraph(line, styles["small"]))

    story.append(Paragraph("Function: _cors_headers()", styles["h2"]))
    story.append(code_block(
        'def _cors_headers() -> dict:\n'
        '    return {\n'
        '        "Access-Control-Allow-Origin": "*",\n'
        '        "Access-Control-Allow-Headers": "Content-Type,...",\n'
        '        "Access-Control-Allow-Methods": "POST,OPTIONS",\n'
        '    }',
        styles,
    ))
    story.append(Paragraph(
        "CORS = permission note for browsers. If a website on another domain "
        "calls your API, the browser checks these headers. * means any website "
        "(fine for demos; tighten in real production).",
        styles["body"],
    ))
    story.append(Paragraph(
        "Analogy: CORS is like a club bouncer list — which guests (websites) may enter.",
        styles["analogy"],
    ))

    story.append(Paragraph("Function: _response(status_code, body)", styles["h2"]))
    story.append(Paragraph(
        "Builds the exact dictionary shape API Gateway expects: statusCode, headers, body (string).",
        styles["body"],
    ))
    story.append(code_block(
        'return {\n'
        '  "statusCode": status_code,\n'
        '  "headers": {**_cors_headers(), "Content-Type": "application/json"},\n'
        '  "body": json.dumps(body),\n'
        '}',
        styles,
    ))
    for line in [
        "• **_cors_headers() merges CORS headers into the headers dict.",
        "• json.dumps turns a Python dict into a JSON text string.",
        "• If you forget dumps, API Gateway may mis-handle the body.",
    ]:
        story.append(Paragraph(line, styles["small"]))

    story.append(Paragraph("Function: _validate_payload(payload)", styles["h2"]))
    story.append(Paragraph(
        "Teacher checking homework. Returns a LIST of error strings. Empty list = pass.",
        styles["body"],
    ))
    story.append(code_block(
        'errors: list[str] = []\n'
        'text = payload.get("feedback_text", "")\n'
        'if not isinstance(text, str) or not text.strip():\n'
        '    errors.append("\'feedback_text\' is required...")\n'
        'elif len(text) > MAX_FEEDBACK_LENGTH:\n'
        '    errors.append("...maximum allowed length...")\n'
        '# similar checks for category and user_id\n'
        'return errors',
        styles,
    ))
    for line in [
        "• .get(key, default) safely reads a key.",
        "• strip() removes spaces; empty after strip = invalid.",
        "• category must be in ALLOWED_CATEGORIES (lowercased later).",
        "• Collect ALL errors instead of stopping at the first — nicer API.",
    ]:
        story.append(Paragraph(line, styles["small"]))
    story.append(PageBreak())

    story.append(Paragraph("Function: handler(event, context) — THE ENTRY POINT", styles["h2"]))
    story.append(Paragraph(
        "AWS Lambda always looks for a handler function. event = the incoming package "
        "(HTTP method, body, IP…). context = runtime info (usually unused here).",
        styles["body"],
    ))
    story.append(code_block(
        'http_method = event.get("httpMethod", "POST").upper()\n'
        'if http_method == "OPTIONS":\n'
        '    return _response(200, {"message": "CORS preflight OK"})\n'
        '\n'
        'payload = json.loads(event.get("body") or "{}")\n'
        'errors = _validate_payload(payload)\n'
        'if errors:\n'
        '    return _response(400, {"errors": errors})',
        styles,
    ))
    story.append(Paragraph(
        "OPTIONS is the browser’s polite knock before POST. 400 = bad request.",
        styles["body"],
    ))
    story.append(code_block(
        'feedback_id = str(uuid.uuid4())\n'
        'record = {\n'
        '  "feedback_id": feedback_id,\n'
        '  "feedback_text": payload["feedback_text"].strip(),\n'
        '  "category": payload["category"].lower(),\n'
        '  "user_id": payload["user_id"].strip(),\n'
        '  "product_id": payload.get("product_id", "N/A"),\n'
        '  "received_at": datetime.now(tz=timezone.utc).isoformat(),\n'
        '  "source_ip": event.get("requestContext", {})\n'
        '                 .get("identity", {}).get("sourceIp", "unknown"),\n'
        '}',
        styles,
    ))
    for line in [
        "• uuid4 = random unique ticket number.",
        "• isoformat() = standard time string for sorting.",
        "• source_ip from API Gateway context (best-effort).",
    ]:
        story.append(Paragraph(line, styles["small"]))

    story.append(Paragraph("Async invoke — the fire-and-forget moment", styles["h2"]))
    story.append(code_block(
        'lambda_client.invoke(\n'
        '    FunctionName=SENTIMENT_HANDLER_ARN,\n'
        '    InvocationType="Event",  # async\n'
        '    Payload=json.dumps(record).encode(),\n'
        ')\n'
        'return _response(202, {\n'
        '  "message": "Feedback received and queued for analysis.",\n'
        '  "feedback_id": feedback_id,\n'
        '})',
        styles,
    ))
    for line in [
        "• InvocationType='Event' = don’t wait for sentiment to finish.",
        "• 202 Accepted = “I got it; work continues later.”",
        "• If invoke fails, code LOGS the error but STILL returns 202 "
        "(ingestion stays resilient). Failed async work can land in DLQ.",
    ]:
        story.append(Paragraph(line, styles["small"]))

    story.append(info_box("Interview gold from this file", [
        "Explain async vs sync Lambda invoke",
        "Explain why 202 instead of 200",
        "Explain validation before trusting user input",
        "Explain warm-start client reuse outside handler",
        "Say: defined in SAM, not only created by clicking Console",
    ], styles, border=ORANGE, bg=CREAM))

    story.append(Paragraph("Mini Quiz — ingest_handler", styles["h2"]))
    for i, q in enumerate([
        "What HTTP status means “accepted for later work”?",
        "Why create boto3 client outside the handler?",
        "What happens if category is “banana”?",
        "Does ingest wait for Comprehend to finish?",
    ], 1):
        story.append(Paragraph(f"{i}. {q}", styles["bullet"]))
    story.append(PageBreak())

    # sentiment_handler
    story.append(banner("DEEP DIVE: src/sentiment_handler.py", styles, TEAL))
    story.append(Spacer(1, 8))
    story.append(Paragraph(
        "This Lambda is the kitchen. It receives the record from ingest, asks "
        "Amazon Comprehend “how does this text feel?”, pulls key phrases, then "
        "saves the enriched record to DynamoDB and S3.",
        styles["body"],
    ))

    story.append(Paragraph("Imports", styles["h2"]))
    for code, exp in [
        ("from decimal import Decimal", "DynamoDB hates Python float; Decimal is the safe money-like number type."),
        ("from botocore.exceptions import ClientError", "Catch AWS API failures cleanly."),
        ("import boto3", "Clients for comprehend, dynamodb, s3."),
    ]:
        story.append(Paragraph(f"<b>{code}</b> — {exp}", styles["small"]))

    story.append(Paragraph("Clients & env vars", styles["h2"]))
    story.append(code_block(
        'comprehend_client = boto3.client("comprehend", ...)\n'
        'dynamodb_resource = boto3.resource("dynamodb", ...)\n'
        's3_client = boto3.client("s3", ...)\n'
        'DYNAMODB_TABLE_NAME = os.environ.get(...)\n'
        'S3_BUCKET_NAME = os.environ.get(...)\n'
        'SENTIMENT_SCORE_MAP = {"POSITIVE": 1, "NEUTRAL": 0, "MIXED": 0, "NEGATIVE": -1}',
        styles,
    ))
    story.append(Paragraph(
        "client vs resource: client = low-level remote control; resource = friendlier object style for DynamoDB Table.put_item.",
        styles["body"],
    ))

    story.append(Paragraph("_analyse_sentiment(text)", styles["h2"]))
    story.append(code_block(
        'response = comprehend_client.detect_sentiment(\n'
        '    Text=text, LanguageCode=LANGUAGE_CODE)\n'
        'label = response["Sentiment"]\n'
        'return {\n'
        '  "label": label,\n'
        '  "confidence_scores": response["SentimentScore"],\n'
        '  "numeric_score": SENTIMENT_SCORE_MAP.get(label, 0),\n'
        '}',
        styles,
    ))
    story.append(Paragraph(
        "Analogy: Comprehend is a mood ring for sentences. Confidence scores say how sure it is.",
        styles["analogy"],
    ))

    story.append(Paragraph("_extract_key_phrases(text)", styles["h2"]))
    story.append(code_block(
        'response = comprehend_client.detect_key_phrases(...)\n'
        'phrases = [kp["Text"] for kp in response.get("KeyPhrases", [])\n'
        '           if kp.get("Score", 0) >= 0.90]\n'
        'return phrases[:10]',
        styles,
    ))
    for line in [
        "• List comprehension = short loop that builds a list.",
        "• Keep only phrases with confidence >= 0.90.",
        "• Cap at 10 phrases so records stay small.",
    ]:
        story.append(Paragraph(line, styles["small"]))

    story.append(Paragraph("_float_to_decimal(obj)", styles["h2"]))
    story.append(Paragraph(
        "Walks through nested dicts/lists and converts floats to Decimal. "
        "If you skip this, DynamoDB put_item can explode.",
        styles["body"],
    ))
    story.append(Paragraph(
        "Analogy: DynamoDB only accepts special coins (Decimal), not regular pocket change (float).",
        styles["analogy"],
    ))

    story.append(Paragraph("_save_to_dynamodb / _save_to_s3 / _build_s3_key", styles["h2"]))
    story.append(code_block(
        'table.put_item(Item=item)\n'
        '# S3 key pattern:\n'
        'feedback/year=YYYY/month=MM/day=DD/<feedback_id>.json\n'
        's3_client.put_object(Bucket=..., Key=..., Body=..., ContentType="application/json")',
        styles,
    ))
    story.append(Paragraph(
        "Date partitions are like putting homework into folders by day — later analytics tools find files faster. "
        "Docstring used to say Parquet; code writes JSON (honesty fix for interviews).",
        styles["body"],
    ))

    story.append(Paragraph("handler(event, context) steps", styles["h2"]))
    story.append(diagram("""
1. Read feedback_id + text from event
2. If empty text -> return error status
3. Call Comprehend (sentiment + phrases)
4. Build enriched dict (**event + new fields)
5. Save DynamoDB (raise on failure -> retry/DLQ)
6. Save S3 (raise on failure -> retry/DLQ)
7. Return {"status": "success", "feedback_id": ...}
""", styles))
    story.append(Paragraph(
        "raise after ClientError lets Lambda retry or send the message to the SQS Dead Letter Queue "
        "configured in the SAM template.",
        styles["body"],
    ))

    story.append(info_box("Interview lines for sentiment_handler", [
        "I used Amazon Comprehend DetectSentiment and DetectKeyPhrases",
        "I dual-wrote to DynamoDB (ops) and S3 (analytics lake)",
        "I converted floats to Decimal for DynamoDB",
        "Failures raise so DLQ / retries can catch bad jobs",
        "This function is triggered asynchronously by ingest, not by the user waiting",
    ], styles, border=ORANGE, bg=CREAM))
    story.append(PageBreak())

    # wrap
    story.append(Paragraph("12. Volume 1 wrap-up", styles["h1"]))
    story.append(Paragraph(
        "You now know the story, the interview honesty about Console vs IaC, "
        "the root files, and the two write-path Lambdas.",
        styles["body"],
    ))
    story.append(Paragraph("Answers hint for quizzes", styles["h2"]))
    for a in [
        "README does not execute.",
        "Say design targets unless measured.",
        "202 = accepted for async work.",
        "Warm-start reuse saves time.",
        "Invalid category → 400 errors list.",
        "Ingest does NOT wait for Comprehend.",
    ]:
        story.append(Paragraph(f"• {a}", styles["bullet"]))

    story.append(Spacer(1, 20))
    story.append(banner("NEXT: Volume 2 — analytics, SAM template, tests, revision & 50 interview Qs", styles, NAVY))

    doc.build(story, onFirstPage=add_page_number, onLaterPages=add_page_number)
    return path


# ─────────────────────────────────────────────────────────────────────────────
# VOLUME 2
# ─────────────────────────────────────────────────────────────────────────────

def build_volume2():
    styles = make_styles()
    path = OUT_DIR / "AWS_Intelligence_Loop_Beginner_Guide_Volume2.pdf"
    doc = SimpleDocTemplate(
        str(path), pagesize=A4,
        leftMargin=0.75 * inch, rightMargin=0.75 * inch,
        topMargin=0.7 * inch, bottomMargin=0.85 * inch,
        title="AWS Intelligence Loop – Beginner Guide Volume 2",
        author="Programming Teacher Guide",
    )
    story = []

    story.append(Spacer(1, 1.0 * inch))
    story.append(Paragraph("AWS Intelligence Loop", styles["cover_title"]))
    story.append(Paragraph("Beginner Teaching Book — VOLUME 2", styles["cover_sub"]))
    story.append(Spacer(1, 0.2 * inch))
    story.append(banner("analytics • SAM IaC • tests • demo • revision • interview bank", styles, TEAL))
    story.append(Spacer(1, 0.3 * inch))
    story.append(info_box("Includes interview reminders", [
        "You built this with CODE + SAM, not Console-only clicking",
        "You cleaned up AWS resources to save cost — that’s good",
        "Local demo + pytest prove the pipeline without a live bill",
        "Honest metrics language: design targets",
    ], styles, border=ORANGE, bg=CREAM))
    story.append(PageBreak())

    story.append(Paragraph("Table of Contents — Volume 2", styles["h1"]))
    for t in [
        "1. FILE: src/analytics_handler.py",
        "2. FOLDER: infrastructure/ + template.yaml deep dive",
        "3. Deployment flow (sam build / sam deploy) + teardown story",
        "4. FILE: scripts/run_local_demo.py",
        "5. FOLDER: tests/ (all test files)",
        "6. Complete architecture diagrams",
        "7. Data / API / build / deploy flows",
        "8. 100 important concepts",
        "9. 50 interview Q&A (includes Console vs IaC)",
        "10. Debugging & coding exercises",
        "11. Cheat sheet + glossary",
    ]:
        story.append(Paragraph(t, styles["toc"]))
    story.append(PageBreak())

    # analytics
    story.append(banner("FILE: src/analytics_handler.py", styles, NAVY))
    story.append(Spacer(1, 8))
    story.append(Paragraph(
        "This Lambda is the report card printer. It only READS DynamoDB and "
        "answers GET requests: summary, trend, category.",
        styles["body"],
    ))
    story.append(Paragraph("Endpoints", styles["h2"]))
    story.append(diagram("""
GET /analytics/summary?days=30   -> overall counts & percentages
GET /analytics/trend?days=7      -> day-by-day chart data
GET /analytics/category/product  -> one category breakdown
OPTIONS /*                       -> CORS preflight
""", styles))

    story.append(Paragraph("Key imports", styles["h2"]))
    story.append(Paragraph(
        "<b>from boto3.dynamodb.conditions import Attr</b> — build filter expressions "
        "like “received_at greater than cutoff”. (Key was removed because unused.)",
        styles["body"],
    ))

    story.append(Paragraph("_scan_recent(days)", styles["h2"]))
    story.append(code_block(
        'cutoff = (datetime.now(tz=timezone.utc) - timedelta(days=days)).isoformat()\n'
        'scan_kwargs = {"FilterExpression": Attr("received_at").gte(cutoff), ...}\n'
        'while True:\n'
        '    response = table.scan(**scan_kwargs)\n'
        '    items.extend(...)\n'
        '    if not response.get("LastEvaluatedKey"): break\n'
        '    scan_kwargs["ExclusiveStartKey"] = last_key',
        styles,
    ))
    story.append(Paragraph(
        "Scan reads the table with a filter. Fine for demos/small data. "
        "Code comments say: for huge production volume, prefer GSI/Athena. "
        "Interviewers LOVE that you know scan vs query tradeoffs.",
        styles["body"],
    ))
    story.append(Paragraph(
        "Analogy: Scan = walking every aisle looking for red apples. "
        "Query/GSI = going straight to the apple shelf.",
        styles["analogy"],
    ))

    story.append(Paragraph("Aggregation helpers", styles["h2"]))
    for name, desc in [
        ("_compute_summary", "Counts POSITIVE/NEGATIVE/… and average score."),
        ("_compute_category_breakdown", "Buckets by category; optional filter."),
        ("_compute_daily_trend", "Groups by YYYY-MM-DD for line charts."),
        ("_decimal_to_float", "Opposite of sentiment’s float→Decimal for JSON."),
    ]:
        story.append(Paragraph(f"• <b>{name}</b> — {desc}", styles["bullet"]))

    story.append(Paragraph("handler routing", styles["h2"]))
    story.append(code_block(
        'path = event.get("path", "/analytics/summary")\n'
        'if "/summary" in path: return summary\n'
        'if "/trend" in path: return trend\n'
        'if "/category" in path: parse last path part as category\n'
        'else: 404',
        styles,
    ))
    story.append(Paragraph(
        "What if deleted? Dashboards/API consumers lose read endpoints. "
        "Writes (ingest/sentiment) still work.",
        styles["warn"],
    ))
    story.append(PageBreak())

    # template.yaml
    story.append(banner("FILE: infrastructure/template.yaml  (IaC — NOT Console-only)", styles, ORANGE))
    story.append(Spacer(1, 8))
    story.append(Paragraph(
        "This is your LEGO instruction booklet. AWS SAM (Serverless Application Model) "
        "extends CloudFormation. When you run sam deploy, AWS builds ALL resources "
        "from this file. That is how you prove you didn’t only click Console buttons.",
        styles["body"],
    ))
    story.append(Paragraph(
        "Interview line: “template.yaml is the source of truth; Console was for "
        "verification and cleanup.”",
        styles["quote"],
    ))

    story.append(Paragraph("Header", styles["h2"]))
    story.append(code_block(
        'AWSTemplateFormatVersion: "2010-09-09"\n'
        'Transform: AWS::Serverless-2016-10-31\n'
        'Globals:\n'
        '  Function:\n'
        '    Runtime: python3.12\n'
        '    MemorySize: 256\n'
        '    Timeout: 30\n'
        '    Environment:\n'
        '      Variables:\n'
        '        DYNAMODB_TABLE_NAME: !Ref SentimentFeedbackTable\n'
        '        ...',
        styles,
    ))
    for line in [
        "• Transform tells CloudFormation to understand SAM shortcuts.",
        "• Globals apply to every Function unless overridden.",
        "• !Ref = “insert the name/id of that resource here”.",
    ]:
        story.append(Paragraph(line, styles["small"]))

    story.append(Paragraph("Parameters", styles["h2"]))
    story.append(Paragraph(
        "Environment = dev|staging|prod. Like labeling toy boxes so you don’t mix them.",
        styles["analogy"],
    ))

    story.append(Paragraph("Major Resources (what the template creates)", styles["h2"]))
    rows = [
        [Paragraph("<b>Resource</b>", styles["small"]),
         Paragraph("<b>Kid meaning</b>", styles["small"])],
        [Paragraph("SentimentFeedbackTable", styles["small"]),
         Paragraph("DynamoDB notebook + GSI by category", styles["small"])],
        [Paragraph("FeedbackDataLakeBucket", styles["small"]),
         Paragraph("S3 closet with encryption + lifecycle", styles["small"])],
        [Paragraph("LambdaExecutionRole", styles["small"]),
         Paragraph("Permission badge (least privilege IAM)", styles["small"])],
        [Paragraph("IngestFeedbackFunction", styles["small"]),
         Paragraph("Door greeter Lambda + POST /feedback", styles["small"])],
        [Paragraph("SentimentAnalysisFunction", styles["small"]),
         Paragraph("Feeling detective + DLQ", styles["small"])],
        [Paragraph("AnalyticsFunction", styles["small"]),
         Paragraph("Report Lambda + GET routes", styles["small"])],
        [Paragraph("SentimentApi", styles["small"]),
         Paragraph("API Gateway front door + CORS", styles["small"])],
        [Paragraph("SentimentDLQ", styles["small"]),
         Paragraph("Lost-and-found queue for failures", styles["small"])],
        [Paragraph("CloudWatch Alarms", styles["small"]),
         Paragraph("Smoke alarms for errors / DLQ depth", styles["small"])],
    ]
    t = Table(rows, colWidths=[2.6 * inch, 3.9 * inch])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("BACKGROUND", (0, 1), (-1, -1), SOFT),
        ("GRID", (0, 0), (-1, -1), 0.4, TEAL),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    story.append(t)
    story.append(Spacer(1, 8))

    story.append(Paragraph("IAM least privilege", styles["h2"]))
    story.append(Paragraph(
        "The role only allows needed actions: DynamoDB put/get/query/scan, S3 put/get/list, "
        "Comprehend detect_*, and lambda:InvokeFunction on the sentiment function. "
        "Analogy: a key that opens only certain rooms, not the whole school.",
        styles["body"],
    ))

    story.append(Paragraph("CodeUri: src/", styles["h2"]))
    story.append(Paragraph(
        "SAM packages the src/ folder. Handler names like ingest_handler.handler mean "
        "“file ingest_handler.py, function handler”.",
        styles["body"],
    ))

    story.append(Paragraph("Outputs", styles["h2"]))
    story.append(Paragraph(
        "After deploy, CloudFormation prints API URLs and table/bucket names — "
        "so you copy the endpoint without digging blindly in Console.",
        styles["body"],
    ))
    story.append(PageBreak())

    # deploy + teardown
    story.append(Paragraph("3. Deploy flow + “I cleaned the Console” story", styles["h1"]))
    story.append(diagram("""
Developer laptop
   |
   |  sam build --template infrastructure/template.yaml
   v
.aws-sam/ build artifacts
   |
   |  sam deploy --guided  (or sam deploy)
   v
CloudFormation Stack creates:
  API + Lambdas + DynamoDB + S3 + IAM + DLQ + Alarms
   |
   |  You test with POST /feedback and GET /analytics
   v
SUCCESS — then to save money:
   Delete stack / remove resources in Console or:
   sam delete / cloudformation delete-stack
   |
   v
GitHub code + template STILL exist  --> you can rebuild anytime
""", styles))
    story.append(Paragraph(
        "Say this: “I validated on AWS, then tore down resources. The project remains "
        "interview-ready because IaC + tests + local demo remain.”",
        styles["quote"],
    ))
    story.append(PageBreak())

    # local demo
    file_section(
        story, styles,
        path="scripts/run_local_demo.py",
        purpose=[
            "Practice the pipeline without AWS credentials or cost. "
            "Mocks Comprehend answers and prints a colorful summary; writes sample JSON under docs/.",
        ],
        used_by=["You in interviews/demos", "Anyone cloning the repo"],
        when_runs=["When you run: python scripts/run_local_demo.py"],
        snippets=[
            ("Sample data + mocks",
             "SAMPLE_FEEDBACK = [ {...}, ... ]\n"
             "MOCK_SENTIMENTS = [_POS, _NEG, _NEU, ...]\n"
             "MOCK_PHRASES = {\"KeyPhrases\": [...]}",
             ["• Fake customers + fake AI answers."]),
            ("Windows-safe printing",
             "LINE = '-' * 65\n"
             "def _safe_print(...): try print except UnicodeEncodeError...",
             ["• Fixed crash on Windows consoles that hate fancy box characters."]),
            ("main()",
             "for each sample -> _process_feedback -> print\n"
             "save docs/sample_enriched_output.json",
             ["• Simulates S3 write as a local file."]),
        ],
        analogies=["Local demo = flight simulator — practice flying without burning jet fuel (AWS money)."],
        delete_effect=["Harder to demo offline; interviewers can’t see sample output easily."],
        memory="local demo = no AWS bill.",
        quiz=["Does this call real Comprehend?", "Where is output saved?", "Why _safe_print?"],
        interview_qs=[
            "How do you demo without AWS credentials?",
            "What is mocked vs real in the local script?",
        ],
    )
    story.append(PageBreak())

    # tests
    story.append(Paragraph("5. FOLDER: tests/", styles["h1"]))
    story.append(Paragraph(
        "Tests are robots that press buttons on your functions and check answers. "
        "41 tests currently pass. Say this proudly in interviews.",
        styles["body"],
    ))

    file_section(
        story, styles,
        path="tests/conftest.py",
        purpose=["Adds project root to sys.path so imports like src.ingest_handler work."],
        used_by=["pytest automatically loads conftest.py"],
        when_runs=["At the start of every pytest session."],
        snippets=[
            ("Idea",
             "ROOT = Path(__file__).resolve().parents[1]\n"
             "sys.path.insert(0, str(ROOT))",
             ["• parents[1] = project root folder."]),
        ],
        analogies=["conftest = setting up the desk before the exam."],
        delete_effect=["Imports may fail depending on how you run pytest."],
        memory="conftest configures tests.",
        quiz=["Who imports conftest?"],
        interview_qs=["What is pytest conftest.py used for?"],
    )

    story.append(Paragraph("test_ingest_handler.py — what it proves", styles["h2"]))
    for x in [
        "Valid payload → 202 + feedback_id",
        "Bad JSON / missing fields → 400",
        "OPTIONS → 200 + CORS headers",
        "Async invoke uses InvocationType=Event",
        "If sentiment invoke throws, ingest STILL returns 202",
    ]:
        story.append(Paragraph(f"• {x}", styles["bullet"]))

    story.append(Paragraph("test_sentiment_handler.py — what it proves", styles["h2"]))
    for x in [
        "Float→Decimal conversion",
        "S3 key has year=/month=/day=",
        "Key phrases below 0.90 filtered out",
        "put_item and put_object called",
        "Empty text → error status",
        "Comprehend ClientError propagates",
    ]:
        story.append(Paragraph(f"• {x}", styles["bullet"]))

    story.append(Paragraph("test_analytics_handler.py — what it proves", styles["h2"]))
    for x in [
        "summary/trend/category routes return 200",
        "unknown path → 404",
        "scan failure → 500",
        "aggregation math for sample items",
    ]:
        story.append(Paragraph(f"• {x}", styles["bullet"]))

    story.append(Paragraph(
        "Tests use unittest.mock.patch to fake AWS clients — no real cloud calls.",
        styles["body"],
    ))
    story.append(PageBreak())

    # diagrams pack
    story.append(Paragraph("6–7. Complete diagrams pack", styles["h1"]))
    story.append(Paragraph("Project architecture", styles["h2"]))
    story.append(diagram("""
[Client]--POST-->[API GW]-->[Ingest Lambda]--async-->[Sentiment Lambda]
                                                      |            |
                                                      v            v
                                                 [DynamoDB]      [S3]
                                                      ^
[Client]--GET--->[API GW]-->[Analytics Lambda]--------'
                                                      |
                                                 [QuickSight]
""", styles))
    story.append(Paragraph("Build & deploy", styles["h2"]))
    story.append(diagram("""
code + template.yaml -> sam build -> sam deploy -> CloudFormation -> AWS resources
""", styles))
    story.append(Paragraph("Auth note", styles["h2"]))
    story.append(Paragraph(
        "This demo API uses open CORS and no Cognito/JWT in template. "
        "In a real company you’d add authorizers. Be honest: “demo security; "
        "production would add auth.”",
        styles["warn"],
    ))
    story.append(PageBreak())

    # 100 concepts
    story.append(Paragraph("8. 100 important concepts (revision)", styles["h1"]))
    concepts = [
        "AWS", "Cloud", "Serverless", "Lambda", "API Gateway", "DynamoDB", "S3",
        "Comprehend", "QuickSight", "IAM", "Role", "Policy", "Least privilege",
        "CloudWatch", "Alarm", "SQS", "DLQ", "SAM", "CloudFormation", "IaC",
        "Stack", "Resource", "Parameter", "Output", "!Ref", "!GetAtt", "!Sub",
        "Transform", "Globals", "Runtime", "Handler", "CodeUri", "Environment variable",
        "Warm start", "Cold start", "Timeout", "MemorySize", "boto3", "botocore",
        "client vs resource", "JSON", "HTTP", "POST", "GET", "OPTIONS", "CORS",
        "status 200", "status 202", "status 400", "status 404", "status 500",
        "UUID", "UTC timestamp", "isoformat", "Validation", "Payload", "event",
        "context", "Async invoke", "InvocationType Event", "Sentiment", "Key phrases",
        "Confidence score", "Decimal", "float problem", "put_item", "put_object",
        "Partition key", "Sort key", "GSI", "Scan vs Query", "FilterExpression",
        "Pagination LastEvaluatedKey", "Data lake", "Date partition", "Encryption AES256",
        "Versioning", "Lifecycle IA", "PITR", "Throughput design target", "p99 latency",
        "pytest", "unittest.mock", "patch", "moto", "conftest", "Import path",
        "Reserved word lambda", "src package", "Local demo", "Mocking", "Git",
        ".gitignore", "LICENSE MIT", "README", "Design target vs measured metric",
        "Console vs IaC", "Teardown for cost", "Portfolio honesty", "Dead letter queue",
        "Idempotency idea", "Observability", "Retry", "Separation of concerns",
        "Dual write DynamoDB+S3", "Analytics aggregation", "Category taxonomy",
    ]
    # unique trim to ~100
    concepts = concepts[:100]
    cols = 2
    data = []
    for i in range(0, len(concepts), cols):
        row = []
        for j in range(cols):
            if i + j < len(concepts):
                row.append(Paragraph(f"{i+j+1}. {concepts[i+j]}", styles["small"]))
            else:
                row.append("")
        data.append(row)
    t = Table(data, colWidths=[3.25 * inch, 3.25 * inch])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), SOFT),
        ("BOX", (0, 0), (-1, -1), 1, TEAL),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
    ]))
    story.append(t)
    story.append(PageBreak())

    # 50 interview Q&A
    story.append(Paragraph("9. 50 Interview Questions with Answers", styles["h1"]))
    qa = [
        ("What does this project do?",
         "Serverless pipeline: ingest feedback via API, analyze sentiment with Comprehend, store in DynamoDB+S3, expose analytics."),
        ("Did you build it only in AWS Console?",
         "No. Source of truth is SAM/CloudFormation template + Python handlers. Console was for verify/cleanup."),
        ("Why tear down AWS resources?",
         "Cost control. Idle cloud resources cost money. Code remains in GitHub; I can redeploy."),
        ("How do you demo without AWS?",
         "python scripts/run_local_demo.py and pytest — mocks Comprehend/AWS."),
        ("Why two Lambdas for write path?",
         "Separate fast API ack from slower NLP; independent scaling/failure."),
        ("Why 202 Accepted?",
         "Request accepted for async processing; analysis continues after response."),
        ("What is InvocationType Event?",
         "Async Lambda invoke — fire and forget."),
        ("What is Amazon Comprehend?",
         "AWS NLP service; we use DetectSentiment and DetectKeyPhrases."),
        ("Why DynamoDB and S3 both?",
         "DynamoDB for operational reads; S3 as analytics data lake for QuickSight."),
        ("What is a GSI?",
         "Global Secondary Index — query by category + time without full table scan."),
        ("Scan vs Query?",
         "Query uses keys/indexes efficiently; Scan reads broadly (ok for small demo)."),
        ("Why Decimal for DynamoDB?",
         "boto3 resource rejects Python float; Decimal is required."),
        ("What is IAM least privilege?",
         "Role only has permissions needed for this pipeline."),
        ("What is a DLQ?",
         "Dead Letter Queue — failed async sentiment jobs land in SQS for inspection."),
        ("How is infrastructure defined?",
         "infrastructure/template.yaml via AWS SAM."),
        ("What does sam build do?",
         "Packages code/dependencies into deployable artifacts under .aws-sam."),
        ("What does sam deploy do?",
         "Uploads and applies CloudFormation to create/update the stack."),
        ("How do API routes get created?",
         "SAM Events on Function resources (Api path/method)."),
        ("Explain CORS.",
         "Browser security headers allowing cross-origin calls; OPTIONS preflight."),
        ("How do you validate input?",
         "_validate_payload checks text, category, user_id; returns 400 on errors."),
        ("What categories are allowed?",
         "product, service, delivery, support, general."),
        ("How is feedback_id created?",
         "uuid.uuid4() string."),
        ("What if sentiment invoke fails?",
         "Logged; ingest still returns 202 to keep API resilient."),
        ("What if Comprehend fails?",
         "ClientError raised → Lambda retry/DLQ path."),
        ("S3 key layout?",
         "feedback/year=YYYY/month=MM/day=DD/id.json"),
        ("Why date partitions?",
         "Easier analytics filtering by day."),
        ("Analytics endpoints?",
         "GET summary, trend, category/{name}."),
        ("Is there user login?",
         "Not in this demo template; would add authorizer in production."),
        ("Python version?",
         "Lambda runtime python3.12."),
        ("Why rename folder lambda→src?",
         "lambda is reserved keyword; broke imports/tests."),
        ("How many tests?",
         "41 passing unit tests across three handlers."),
        ("How are AWS calls mocked in tests?",
         "unittest.mock.patch on boto3 clients/resources."),
        ("What is moto?",
         "Library to fake AWS services locally (listed in requirements-dev)."),
        ("Design target vs metric?",
         "Targets are architectural goals; measured metrics need CloudWatch evidence."),
        ("How do you monitor failures?",
         "CloudWatch alarms on ingest errors and DLQ depth."),
        ("S3 encryption?",
         "AES256 server-side encryption in template."),
        ("DynamoDB billing mode?",
         "PAY_PER_REQUEST (on-demand)."),
        ("Point-in-time recovery?",
         "Enabled on the table in template."),
        ("What is Warm start?",
         "Reusing a warm Lambda container; clients outside handler get reused."),
        ("Cold start?",
         "First invoke pays startup cost; still okay for this workload."),
        ("How would you secure the API?",
         "API Gateway authorizer (Cognito/JWT), tighter CORS, WAF."),
        ("How would you scale?",
         "Serverless autoscales; watch DynamoDB/scan costs; move analytics to Athena."),
        ("Idempotency?",
         "Could key on feedback_id; currently UUID per request."),
        ("PII concerns?",
         "Avoid logging full text in prod; DataTraceEnabled false on API."),
        ("QuickSight connection?",
         "Point SPICE/dataset at S3 prefix/manifest."),
        ("Why SAM over clicking Console?",
         "Repeatable, reviewable, versioned infrastructure."),
        ("Can you redeploy after delete?",
         "Yes — sam build && sam deploy from the same template."),
        ("What is in requirements.txt?",
         "boto3 and botocore."),
        ("Difference requirements-dev?",
         "Adds pytest, coverage, moto for local testing."),
        ("Biggest lesson?",
         "Decouple ingest from NLP; IaC + tests beat console-only demos."),
    ]
    for i, (q, a) in enumerate(qa, 1):
        story.append(Paragraph(f"<b>Q{i}. {q}</b>", styles["small"]))
        story.append(Paragraph(f"A: {a}", styles["body"]))
        if i % 10 == 0:
            story.append(Spacer(1, 4))
    story.append(PageBreak())

    # exercises
    story.append(Paragraph("10. Debugging & coding exercises", styles["h1"]))
    story.append(Paragraph("30 debugging exercises (try these)", styles["h2"]))
    debugs = [
        "Change category to 'banana' — expect 400.",
        "Send body NOT_JSON — expect 400.",
        "Unset SENTIMENT_HANDLER_ARN — ingest still 202 with warning log.",
        "Make feedback_text empty — validation error.",
        "Make text length 2001 — max length error.",
        "Patch invoke to raise — still 202.",
        "Break float_to_decimal — DynamoDB put fails.",
        "Lower phrase threshold to 0.5 — more phrases kept.",
        "Wrong S3 bucket env — put_object ClientError.",
        "Empty feedback in sentiment handler — status error.",
        "Analytics path /analytics/foo — 404.",
        "Mock scan raise — 500.",
        "days=1 vs days=30 — different item sets.",
        "Remove CORS headers — browser preflight fails.",
        "Use sync invoke instead of Event — API slower.",
        "Print event in ingest — see API Gateway shape.",
        "Remove Decimal conversion only on nested scores — subtle bug.",
        "Typo in Handler name in SAM — deploy fails.",
        "Wrong CodeUri — Lambda missing code.",
        "IAM missing comprehend permission — runtime error.",
        "IAM missing dynamodb PutItem — write fails.",
        "DLQ alarm threshold 1 — alarm on first failure.",
        "Local demo on Windows cp1252 — ensure _safe_print works.",
        "Import from lambda. — SyntaxError (why we use src).",
        "Forget json.dumps on response body — API issues.",
        "Use float in put_item — TypeError.",
        "Scan without pagination — missing items on large tables.",
        "Category path parsing edge cases.",
        "Timezone naive datetime — sorting surprises.",
        "Commit .env by mistake — practice .gitignore.",
    ]
    for i, d in enumerate(debugs, 1):
        story.append(Paragraph(f"{i}. {d}", styles["small"]))

    story.append(Paragraph("20 coding exercises", styles["h2"]))
    codes = [
        "Add rating field 1–5 with validation.",
        "Reject banned words list.",
        "Add GET /feedback/{id} read from DynamoDB.",
        "Switch analytics scan to GSI query by category.",
        "Write Parquet to S3 instead of JSON.",
        "Add Cognito authorizer in SAM.",
        "Emit custom CloudWatch metrics.",
        "Add retry with backoff around Comprehend.",
        "Store processing_version from env.",
        "Add MIXED handling in summary charts.",
        "Create GitHub Action to run pytest.",
        "Add makefile with demo/test/deploy targets.",
        "Support language_code per request.",
        "Add request id to logs.",
        "Implement idempotency with client token.",
        "Add SQS between ingest and sentiment.",
        "Terraform rewrite of the same architecture.",
        "Front-end form that POSTs to /feedback.",
        "Athena table over S3 partitions.",
        "Alarm to SNS email on DLQ depth.",
    ]
    for i, c in enumerate(codes, 1):
        story.append(Paragraph(f"{i}. {c}", styles["small"]))
    story.append(PageBreak())

    # mistakes + cheat + glossary
    story.append(Paragraph("Common beginner mistakes", styles["h1"]))
    for m in [
        "Building only in Console with no template (hard to rebuild/explain).",
        "Leaving stacks running and getting billed.",
        "Claiming unverified metrics as facts.",
        "Naming Python package lambda.",
        "Forgetting Decimal for DynamoDB.",
        "Using sync invoke and wondering why API is slow.",
        "Committing secrets or PAT tokens in git remote URLs.",
        "Assuming scan is fine forever at huge scale.",
        "No tests — fear of changing code.",
        "Saying the project is dead because Console was cleaned — wrong!",
    ]:
        story.append(Paragraph(f"• {m}", styles["bullet"]))

    story.append(Paragraph("Cheat sheet", styles["h1"]))
    story.append(code_block(
        "Local demo:  python scripts/run_local_demo.py\n"
        "Tests:       pytest tests/ -v\n"
        "Build:       sam build --template infrastructure/template.yaml\n"
        "Deploy:      sam deploy --guided\n"
        "Ingest:      POST /feedback\n"
        "Analytics:   GET /analytics/summary?days=30\n"
        "Interview:   IaC + code first; Console for verify/cleanup; teardown OK",
        styles,
    ))

    story.append(Paragraph("Glossary", styles["h1"]))
    glossary = [
        ("API", "Doorway for programs to talk using HTTP."),
        ("Async", "Start work without waiting for it to finish."),
        ("boto3", "Python library to control AWS."),
        ("CloudFormation", "AWS service that builds resources from templates."),
        ("Comprehend", "AWS AI for text feelings/phrases."),
        ("CORS", "Browser rules for cross-site API calls."),
        ("DLQ", "Queue for failed messages."),
        ("DynamoDB", "Fast NoSQL database."),
        ("Handler", "Function AWS Lambda starts."),
        ("IaC", "Infrastructure as Code — cloud via files."),
        ("IAM", "Permissions system for AWS."),
        ("JSON", "Common text format for APIs."),
        ("Lambda", "Run code without managing servers."),
        ("S3", "Object storage buckets."),
        ("SAM", "Simpler serverless CloudFormation flavor."),
        ("Sentiment", "Positive/negative/neutral feeling."),
        ("Stack", "Group of related AWS resources."),
        ("UUID", "Unique random id."),
    ]
    for k, v in glossary:
        story.append(Paragraph(f"<b>{k}</b> — {v}", styles["small"]))

    story.append(Spacer(1, 16))
    story.append(banner("You can explain this project confidently. Rebuild from code anytime.", styles, TEAL))
    story.append(Spacer(1, 8))
    story.append(Paragraph(
        "Final interview sentence to memorize: "
        "“I implemented a serverless sentiment pipeline with AWS SAM and Python Lambdas; "
        "I validated it on AWS, deleted resources to control cost, and I can demo locally "
        "or redeploy from the template.”",
        styles["quote"],
    ))

    doc.build(story, onFirstPage=add_page_number, onLaterPages=add_page_number)
    return path


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    p1 = build_volume1()
    p2 = build_volume2()
    print(f"Wrote: {p1}")
    print(f"Wrote: {p2}")


if __name__ == "__main__":
    main()
