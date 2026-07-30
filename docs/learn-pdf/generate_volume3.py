#!/usr/bin/env python3
"""Volume 3: Line-by-line encyclopedia of every source file + interview scripts."""

from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle,
    HRFlowable,
)

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
NAVY = colors.HexColor("#0B3D5C")
TEAL = colors.HexColor("#0E7C7B")
ORANGE = colors.HexColor("#E07A3D")
SOFT = colors.HexColor("#F1F5F9")
PAGE_W, PAGE_H = A4


def styles():
    b = getSampleStyleSheet()
    return {
        "title": ParagraphStyle("t", parent=b["Title"], fontSize=22, textColor=NAVY, alignment=TA_CENTER),
        "h1": ParagraphStyle("h1", parent=b["Heading1"], fontSize=16, textColor=NAVY, spaceBefore=12, spaceAfter=8),
        "h2": ParagraphStyle("h2", parent=b["Heading2"], fontSize=12, textColor=TEAL, spaceBefore=8, spaceAfter=4),
        "body": ParagraphStyle("body", parent=b["Normal"], fontSize=9, leading=12, alignment=TA_JUSTIFY, spaceAfter=4),
        "small": ParagraphStyle("small", parent=b["Normal"], fontSize=8, leading=10, spaceAfter=2),
        "line": ParagraphStyle("line", fontName="Courier", fontSize=7.5, leading=10, textColor=NAVY, backColor=SOFT),
        "explain": ParagraphStyle(
            "explain", parent=b["Normal"], fontSize=8, leading=10, leftIndent=8,
            textColor=colors.HexColor("#334155"), spaceAfter=3,
        ),
        "banner": ParagraphStyle(
            "banner", fontSize=10, textColor=colors.white, alignment=TA_CENTER, fontName="Helvetica-Bold",
        ),
        "quote": ParagraphStyle(
            "quote", parent=b["Normal"], fontSize=9, leading=12, textColor=NAVY,
            leftIndent=10, spaceBefore=4, spaceAfter=4,
        ),
        "toc": ParagraphStyle("toc", parent=b["Normal"], fontSize=10, leading=14, textColor=NAVY),
    }


def page_num(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(NAVY)
    canvas.drawCentredString(PAGE_W / 2, 0.5 * inch, f"Volume 3 — Page {canvas.getPageNumber()}")
    canvas.restoreState()


def banner(text, s, bg=NAVY):
    t = Table([[Paragraph(text, s["banner"])]], colWidths=[6.5 * inch])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    return t


def explain_line(story, s, lineno, code, explanation):
    safe = code.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    story.append(Paragraph(f"<b>L{lineno:03d}</b>  {safe}", s["line"]))
    if explanation:
        story.append(Paragraph(explanation, s["explain"]))


def auto_explain(line: str) -> str:
    t = line.strip()
    if not t:
        return "Blank line for readability."
    if t.startswith('"""') or t.startswith("'''"):
        return "Docstring marker — human description of the file/function."
    if t.startswith("#"):
        return f"Comment for humans: {t[1:].strip()[:90]}"
    if t.startswith("import ") or t.startswith("from "):
        return f"Import statement — brings in a tool/library: `{t}`"
    if t.startswith("def "):
        name = t[4:].split("(")[0]
        return f"Defines function `{name}` — a reusable recipe of steps."
    if t.startswith("class "):
        return f"Defines a class (group of related tests/functions): `{t}`"
    if "os.environ.get" in t:
        return "Reads an environment variable (setting injected by SAM/Lambda)."
    if "boto3.client" in t:
        return "Creates a low-level AWS remote-control client."
    if "boto3.resource" in t:
        return "Creates a higher-level AWS resource helper (DynamoDB Table API)."
    if "logging.getLogger" in t:
        return "Creates the logger used to write CloudWatch diary notes."
    if "json.loads" in t:
        return "Parses JSON text into a Python dict."
    if "json.dumps" in t:
        return "Turns a Python object into JSON text."
    if "uuid.uuid4" in t:
        return "Creates a unique random ID (ticket number)."
    if "InvocationType" in t:
        return "Async fire-and-forget invoke so ingest can return quickly."
    if "detect_sentiment" in t:
        return "Calls Amazon Comprehend to classify feeling of the text."
    if "detect_key_phrases" in t:
        return "Calls Amazon Comprehend to extract important phrases."
    if "put_item" in t:
        return "Writes one item into DynamoDB."
    if "put_object" in t:
        return "Uploads a file/object into S3."
    if "table.scan" in t:
        return "Reads items from DynamoDB with a filter (scan)."
    if "return _response" in t or t.startswith("return {"):
        return "Returns a result to API Gateway or to the Lambda runtime."
    if t.startswith("if ") or t.startswith("elif ") or t.startswith("else"):
        return f"Decision branch: `{t}`"
    if t.startswith("for ") or t.startswith("while "):
        return f"Loop — repeat steps: `{t}`"
    if t.startswith("try:") or t.startswith("except"):
        return "Error handling block — catch problems safely."
    if t.startswith("raise"):
        return "Re-raise error so Lambda can retry or send to DLQ."
    if t.startswith("@patch") or "patch(" in t:
        return "Test helper — replaces real AWS with a fake."
    if "assert" in t:
        return "Test check — fails the test if the claim is false."
    if t.startswith("Type:") or t.startswith("Properties:") or t.startswith("Resources:"):
        return "CloudFormation/SAM structure keyword."
    if "!Ref" in t or "!GetAtt" in t or "!Sub" in t:
        return "SAM/CloudFormation intrinsic — wires resources together."
    if "Handler:" in t:
        return "Tells Lambda which Python function to start."
    if "CodeUri:" in t:
        return "Folder of code to package for this Lambda."
    if "Action:" in t or t.startswith("- Effect:"):
        return "IAM permission rule fragment."
    return "Part of the program logic — keep reading nearby lines for context."


def dump_file(story, s, rel: str, intro: str):
    path = ROOT / rel
    story.append(banner(f"LINE-BY-LINE: {rel}", s, TEAL))
    story.append(Spacer(1, 6))
    story.append(Paragraph(intro, s["body"]))
    story.append(HRFlowable(width="100%", thickness=1, color=TEAL, spaceBefore=4, spaceAfter=6))
    if not path.exists():
        story.append(Paragraph(f"Missing file: {rel}", s["body"]))
        return
    lines = path.read_text(encoding="utf-8").splitlines()
    story.append(Paragraph(f"Total lines: {len(lines)}", s["small"]))
    for i, line in enumerate(lines, 1):
        explain_line(story, s, i, line if line.strip() else " ", auto_explain(line))
        if i % 45 == 0:
            story.append(PageBreak())
            story.append(banner(f"LINE-BY-LINE continued: {rel}", s, NAVY))
            story.append(Spacer(1, 6))
    story.append(PageBreak())


def build():
    s = styles()
    out = OUT / "AWS_Intelligence_Loop_Beginner_Guide_Volume3_LineByLine.pdf"
    doc = SimpleDocTemplate(
        str(out), pagesize=A4,
        leftMargin=0.7 * inch, rightMargin=0.7 * inch,
        topMargin=0.65 * inch, bottomMargin=0.8 * inch,
        title="Volume 3 Line-by-Line Encyclopedia",
    )
    story = []
    story.append(Spacer(1, 0.8 * inch))
    story.append(Paragraph("AWS Intelligence Loop", s["title"]))
    story.append(Paragraph("Volume 3 — Line-by-Line Code Encyclopedia", s["h1"]))
    story.append(banner("Every important source file, almost every line explained", s, ORANGE))
    story.append(Spacer(1, 10))
    story.append(Paragraph(
        "Use this volume with Volume 1 and 2. When an interview asks "
        "“what does this line do?”, open this book.",
        s["body"],
    ))
    story.append(Paragraph(
        "Interview reminder: You built this with CODE + SAM (template.yaml), not Console-only. "
        "You cleaned AWS after testing to save money. Local demo + tests still prove the pipeline.",
        s["quote"],
    ))
    story.append(PageBreak())

    story.append(Paragraph("Contents", s["h1"]))
    for t in [
        "A. Interview scripts (Console vs IaC) — memorize these",
        "B. src/ingest_handler.py",
        "C. src/sentiment_handler.py",
        "D. src/analytics_handler.py",
        "E. scripts/run_local_demo.py",
        "F. tests/* (all test modules)",
        "G. infrastructure/template.yaml",
        "H. Root config files",
    ]:
        story.append(Paragraph(t, s["toc"]))
    story.append(PageBreak())

    story.append(banner("A. INTERVIEW SCRIPTS — INCLUDE THESE", s, ORANGE))
    story.append(Spacer(1, 8))
    scripts = [
        ("Full honest pitch",
         "I didn’t build this by only clicking in the AWS Console. I defined infrastructure in AWS SAM "
         "(infrastructure/template.yaml), wrote Python Lambdas for ingest, sentiment, and analytics, "
         "deployed with sam build/deploy, validated the flow, then deleted resources to avoid idle cost. "
         "I demo with a local mock script and unit tests, and I can redeploy anytime from GitHub."),
        ("If asked: is it live now?",
         "Not currently running on my account — I tore the stack down after validation. The source of truth "
         "is the IaC template and code. Redeploy takes a sam build and sam deploy."),
        ("If asked: did you use Console at all?",
         "Yes — for CloudWatch logs, checking DynamoDB/S3 writes, and cleanup. Design and rebuild live in code."),
        ("If asked: frontend/React?",
         "This repo is backend serverless API + NLP pipeline. A website could POST to /feedback later; "
         "the front door today is API Gateway."),
        ("Whiteboard closer",
         "Client → API Gateway → ingest (202) → async sentiment (Comprehend) → DynamoDB + S3 → analytics GET / QuickSight."),
    ]
    for title, text in scripts:
        story.append(Paragraph(title, s["h2"]))
        story.append(Paragraph(text, s["quote"]))
    story.append(PageBreak())

    dump_file(story, s, "src/ingest_handler.py",
              "Door greeter Lambda. Validates JSON, creates feedback_id, async-invokes sentiment, returns 202.")
    dump_file(story, s, "src/sentiment_handler.py",
              "Feeling detective Lambda. Comprehend + DynamoDB + S3 dual write.")
    dump_file(story, s, "src/analytics_handler.py",
              "Report Lambda. Read-only DynamoDB aggregations for summary/trend/category.")
    dump_file(story, s, "scripts/run_local_demo.py",
              "Offline demo with mocked Comprehend — interview-safe, no AWS bill.")
    dump_file(story, s, "tests/conftest.py",
              "Puts project root on sys.path for imports.")
    dump_file(story, s, "tests/test_ingest_handler.py",
              "Proves validation, CORS, 202, async Event invoke, resilience.")
    dump_file(story, s, "tests/test_sentiment_handler.py",
              "Proves Comprehend mocks, Decimal, S3 key, put_item/put_object.")
    dump_file(story, s, "tests/test_analytics_handler.py",
              "Proves routing and aggregation helpers.")
    dump_file(story, s, "infrastructure/template.yaml",
              "IaC blueprint — THIS is how you prove it is not Console-only.")
    dump_file(story, s, "requirements.txt", "Production Python deps for AWS SDK.")
    dump_file(story, s, "requirements-dev.txt", "Developer test tooling.")
    dump_file(story, s, ".gitignore", "Keeps secrets/build junk out of Git.")

    story.append(banner("YOU FINISHED THE LINE-BY-LINE BOOK", s, TEAL))
    story.append(Spacer(1, 8))
    story.append(Paragraph(
        "Practice out loud: pitch → draw architecture → open one handler → run demo/tests → "
        "say Console was cleanup only.",
        s["body"],
    ))

    doc.build(story, onFirstPage=page_num, onLaterPages=page_num)
    return out


if __name__ == "__main__":
    p = build()
    print("Wrote", p)
