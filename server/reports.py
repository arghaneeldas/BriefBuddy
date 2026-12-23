from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate

from .engine import now, quality, verify


def render(p, board_only=False):
    if not verify(p):
        raise ValueError("Ledger mismatch")
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, title="BriefBuddy specification")
    styles = getSampleStyleSheet()
    from pathlib import Path

    from reportlab.lib.colors import HexColor
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    font = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    if font.exists():
        if "BBText" not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont("BBText", str(font)))
        for name in ("Title", "Heading2", "BodyText"):
            styles[name].fontName = "BBText"
    styles["Heading2"].textColor = HexColor("#195e55")
    styles["Heading2"].spaceBefore = 14
    styles["BodyText"].leading = 15
    flow = []

    def line(t, style="BodyText"):
        flow.append(Paragraph(escape(str(t)).replace("\n", "<br/>"), styles[style]))

    line(p["name"] + (" / Boardroom" if board_only else ""), "Title")
    line(
        f"BriefBuddy / v{p['version']} / {'APPROVED' if p['approval'] else 'DRAFT'} / {now()}"
    )
    for title, body in [] if board_only else p["draft"].items():
        line(title, "Heading2")
        line(body)
    for title, rows in (
        []
        if board_only
        else [
            ("Source conversations", p["sources"]),
            ("Clarifications", p["answers"]),
            ("Requirements and evidence", p["requirements"]),
        ]
    ):
        line(title, "Heading2")
        for r in rows:
            line(
                r["id"] + " " + r.get("question", r.get("status", "")) + " " + r["text"]
            )
            if "quote" in r:
                line(r["source"] + " / Original: " + r["quote"])
    if not board_only:
        line("Acceptance and tests", "Heading2")
    for x in [] if board_only else quality(p):
        line(x["id"] + " " + x["criterion"])
        for t in x["tests"]:
            line(t)
    for b in p["boards"]:
        if board_only:
            line("Review snapshot " + b["proposal_hash"])
        line(f"Advisory board / v{b['version']} / {b['verdict']}", "Heading2")
        for r in b["reviews"]:
            line(r["role"], "Heading2")
            if "advice" in r:
                line(
                    "Gemini suggestion / "
                    + r["advice"]["observation"]
                    + " / "
                    + r["advice"]["source"]
                )
                line("Peer question / " + r["advice"]["challenge"])
                line(
                    "Response / " + r["reply"]["answer"] + " / " + r["reply"]["source"]
                )
            line(r["challenge"])
            line(r["assessment"] + " / " + " ".join(r["issues"]) + " " + r["response"])
    if not board_only:
        line("Decision history", "Heading2")
    for e in [] if board_only else p["ledger"]:
        line(f"v{e['version']} {e['at']} {e['actor']} / {e['action']}")
        d = e["details"]
        if isinstance(d, dict):
            line(" ".join(d.get(k, "") for k in ["target", "status", "text"]))
    line("Ledger head: " + p["ledger"][-1]["hash"])

    def footer(c, d):
        c.setFont("Helvetica", 9)
        c.drawString(72, 36, "BriefBuddy   /   Project specification")
        c.drawRightString(520, 36, str(d.page))

    doc.build(flow, onFirstPage=footer, onLaterPages=footer)
    return buf.getvalue()
