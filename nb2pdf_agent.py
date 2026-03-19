import sys
import json
import base64
import io
import re
from datetime import datetime

import nbformat
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Preformatted,
    Table, TableStyle, Image, PageBreak, HRFlowable
)
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.platypus import KeepTogether


# ─────────────────────────────────────────────
# PAGE HEADER & FOOTER
# ─────────────────────────────────────────────

def make_header_footer(notebook_title):
    def header_footer(canvas, doc):
        canvas.saveState()
        width, height = letter

        # Header bar
        canvas.setFillColor(colors.HexColor("#2c3e50"))
        canvas.rect(0, height - 40, width, 40, fill=1, stroke=0)

        # Header text
        canvas.setFillColor(colors.white)
        canvas.setFont("Helvetica-Bold", 11)
        canvas.drawString(30, height - 25, notebook_title)

        canvas.setFont("Helvetica", 9)
        canvas.drawRightString(width - 30, height - 25,
                               datetime.now().strftime("%B %d, %Y"))

        # Footer line
        canvas.setStrokeColor(colors.HexColor("#2c3e50"))
        canvas.setLineWidth(0.5)
        canvas.line(30, 30, width - 30, 30)

        # Page number
        canvas.setFillColor(colors.HexColor("#2c3e50"))
        canvas.setFont("Helvetica", 9)
        canvas.drawCentredString(width / 2, 15, f"Page {doc.page}")

        canvas.restoreState()

    return header_footer


# ─────────────────────────────────────────────
# STYLES
# ─────────────────────────────────────────────

def build_styles():
    base = getSampleStyleSheet()

    styles = {
        "title": ParagraphStyle(
            "NB_Title",
            fontName="Helvetica-Bold",
            fontSize=24,
            textColor=colors.HexColor("#2c3e50"),
            spaceAfter=6,
            alignment=TA_CENTER,
        ),
        "subtitle": ParagraphStyle(
            "NB_Subtitle",
            fontName="Helvetica",
            fontSize=11,
            textColor=colors.HexColor("#7f8c8d"),
            spaceAfter=20,
            alignment=TA_CENTER,
        ),
        "toc_heading": ParagraphStyle(
            "TOC_Heading",
            fontName="Helvetica-Bold",
            fontSize=16,
            textColor=colors.HexColor("#2c3e50"),
            spaceBefore=10,
            spaceAfter=10,
        ),
        "toc_item": ParagraphStyle(
            "TOC_Item",
            fontName="Helvetica",
            fontSize=11,
            textColor=colors.HexColor("#2980b9"),
            spaceAfter=5,
            leftIndent=10,
        ),
        "h1": ParagraphStyle(
            "NB_H1",
            fontName="Helvetica-Bold",
            fontSize=18,
            textColor=colors.HexColor("#2c3e50"),
            spaceBefore=14,
            spaceAfter=6,
            borderPad=4,
        ),
        "h2": ParagraphStyle(
            "NB_H2",
            fontName="Helvetica-Bold",
            fontSize=15,
            textColor=colors.HexColor("#34495e"),
            spaceBefore=12,
            spaceAfter=4,
        ),
        "h3": ParagraphStyle(
            "NB_H3",
            fontName="Helvetica-Bold",
            fontSize=13,
            textColor=colors.HexColor("#7f8c8d"),
            spaceBefore=10,
            spaceAfter=4,
        ),
        "body": ParagraphStyle(
            "NB_Body",
            fontName="Helvetica",
            fontSize=10,
            textColor=colors.HexColor("#2c3e50"),
            spaceAfter=6,
            leading=15,
        ),
        "bullet": ParagraphStyle(
            "NB_Bullet",
            fontName="Helvetica",
            fontSize=10,
            textColor=colors.HexColor("#2c3e50"),
            spaceAfter=3,
            leftIndent=20,
            bulletIndent=10,
            leading=14,
        ),
        "code": ParagraphStyle(
            "NB_Code",
            fontName="Courier",
            fontSize=8.5,
            textColor=colors.HexColor("#2c3e50"),
            backColor=colors.HexColor("#f4f4f4"),
            spaceAfter=2,
            leading=13,
        ),
        "output": ParagraphStyle(
            "NB_Output",
            fontName="Courier",
            fontSize=8.5,
            textColor=colors.HexColor("#1a5276"),
            backColor=colors.HexColor("#eaf4fb"),
            spaceAfter=2,
            leading=13,
        ),
        "error": ParagraphStyle(
            "NB_Error",
            fontName="Courier",
            fontSize=8.5,
            textColor=colors.HexColor("#922b21"),
            backColor=colors.HexColor("#fdedec"),
            spaceAfter=2,
            leading=13,
        ),
        "label": ParagraphStyle(
            "NB_Label",
            fontName="Helvetica-Bold",
            fontSize=8,
            textColor=colors.white,
            spaceAfter=0,
        ),
    }
    return styles


# ─────────────────────────────────────────────
# MARKDOWN → REPORTLAB ELEMENTS
# ─────────────────────────────────────────────

def escape_xml(text):
    text = text.replace("&", "&amp;")
    text = text.replace("<", "&lt;")
    text = text.replace(">", "&gt;")
    return text


def inline_format(text):
    """Handle bold, italic, inline code."""
    text = escape_xml(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"\*(.+?)\*", r"<i>\1</i>", text)
    text = re.sub(r"`(.+?)`", r"<font name='Courier'>\1</font>", text)
    return text


def parse_markdown(source, styles, toc):
    elements = []
    lines = source.split("\n")
    i = 0
    while i < len(lines):
        line = lines[i]

        # Headings
        if line.startswith("### "):
            text = inline_format(line[4:].strip())
            elements.append(Paragraph(text, styles["h3"]))
            toc.append(("  " + line[4:].strip(), "h3"))
        elif line.startswith("## "):
            text = inline_format(line[3:].strip())
            elements.append(Paragraph(text, styles["h2"]))
            toc.append((" " + line[3:].strip(), "h2"))
        elif line.startswith("# "):
            text = inline_format(line[2:].strip())
            elements.append(Paragraph(text, styles["h1"]))
            toc.append((line[2:].strip(), "h1"))

        # Bullet list
        elif line.startswith("- ") or line.startswith("* "):
            text = inline_format(line[2:].strip())
            elements.append(Paragraph(f"• {text}", styles["bullet"]))

        # Horizontal rule
        elif line.strip() in ("---", "***", "___"):
            elements.append(HRFlowable(width="100%", thickness=0.5,
                                       color=colors.HexColor("#bdc3c7")))

        # Empty line
        elif line.strip() == "":
            elements.append(Spacer(1, 4))

        # Normal paragraph
        else:
            text = inline_format(line.strip())
            if text:
                elements.append(Paragraph(text, styles["body"]))

        i += 1

    return elements


# ─────────────────────────────────────────────
# CODE CELL
# ─────────────────────────────────────────────

def make_label(text, bg_color, styles):
    label_style = ParagraphStyle(
        "lbl", fontName="Helvetica-Bold", fontSize=8,
        textColor=colors.white, backColor=bg_color,
        leftIndent=6, spaceBefore=2, spaceAfter=0,
    )
    return Paragraph(text, label_style)


def render_code_cell(source, styles):
    elements = []

    # Label bar
    label_data = [[Paragraph("<b>  IN [ ]  Python</b>", ParagraphStyle(
        "cl", fontName="Helvetica-Bold", fontSize=8,
        textColor=colors.white,
    ))]]
    label_table = Table(label_data, colWidths=["100%"])
    label_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#2c3e50")),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    elements.append(label_table)

    # Code block
    code_lines = source.rstrip()
    code_data = [[Preformatted(code_lines, styles["code"])]]
    code_table = Table(code_data, colWidths=["100%"])
    code_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f4f4f4")),
        ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#cccccc")),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    elements.append(code_table)
    elements.append(Spacer(1, 4))
    return elements


# ─────────────────────────────────────────────
# OUTPUT CELL
# ─────────────────────────────────────────────

def render_outputs(outputs, styles):
    elements = []
    if not outputs:
        return elements

    for output in outputs:
        output_type = output.get("output_type", "")

        # Stream output (print statements)
        if output_type == "stream":
            text = "".join(output.get("text", []))
            if text.strip():
                label_data = [[Paragraph("<b>  OUT  </b>", ParagraphStyle(
                    "ol", fontName="Helvetica-Bold", fontSize=8,
                    textColor=colors.white,
                ))]]
                label_table = Table(label_data, colWidths=["100%"])
                label_table.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#2980b9")),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("TOPPADDING", (0, 0), (-1, -1), 3),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ]))
                elements.append(label_table)

                out_data = [[Preformatted(text.rstrip(), styles["output"])]]
                out_table = Table(out_data, colWidths=["100%"])
                out_table.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#eaf4fb")),
                    ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#aed6f1")),
                    ("LEFTPADDING", (0, 0), (-1, -1), 10),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ]))
                elements.append(out_table)

        # Execute result
        elif output_type in ("execute_result", "display_data"):
            data = output.get("data", {})

            # Image
            if "image/png" in data:
                try:
                    img_data = base64.b64decode(data["image/png"])
                    img = Image(io.BytesIO(img_data), width=4.5 * inch, height=3 * inch)
                    elements.append(Spacer(1, 4))
                    elements.append(img)
                except Exception:
                    pass

            # Text
            elif "text/plain" in data:
                text = "".join(data["text/plain"])
                if text.strip():
                    out_data = [[Preformatted(text.rstrip(), styles["output"])]]
                    out_table = Table(out_data, colWidths=["100%"])
                    out_table.setStyle(TableStyle([
                        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#eaf4fb")),
                        ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#aed6f1")),
                        ("LEFTPADDING", (0, 0), (-1, -1), 10),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                        ("TOPPADDING", (0, 0), (-1, -1), 6),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                    ]))
                    elements.append(out_table)

        # Error
        elif output_type == "error":
            tb = "\n".join(output.get("traceback", []))
            tb = re.sub(r"\x1b\[[0-9;]*m", "", tb)  # strip ANSI colors
            if tb.strip():
                label_data = [[Paragraph("<b>  ERROR  </b>", ParagraphStyle(
                    "el", fontName="Helvetica-Bold", fontSize=8,
                    textColor=colors.white,
                ))]]
                label_table = Table(label_data, colWidths=["100%"])
                label_table.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#c0392b")),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("TOPPADDING", (0, 0), (-1, -1), 3),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ]))
                elements.append(label_table)

                err_data = [[Preformatted(tb.rstrip(), styles["error"])]]
                err_table = Table(err_data, colWidths=["100%"])
                err_table.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#fdedec")),
                    ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#e74c3c")),
                    ("LEFTPADDING", (0, 0), (-1, -1), 10),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ]))
                elements.append(err_table)

        elements.append(Spacer(1, 6))

    return elements


# ─────────────────────────────────────────────
# TITLE PAGE
# ─────────────────────────────────────────────

def build_title_page(notebook_title, styles):
    elements = []
    elements.append(Spacer(1, 1.5 * inch))
    elements.append(Paragraph(notebook_title, styles["title"]))
    elements.append(Spacer(1, 0.1 * inch))
    elements.append(Paragraph("Auto-generated Notebook Report", styles["subtitle"]))
    elements.append(Paragraph(
        datetime.now().strftime("Generated on %B %d, %Y"),
        styles["subtitle"]
    ))
    elements.append(Spacer(1, 0.3 * inch))
    elements.append(HRFlowable(width="80%", thickness=1,
                               color=colors.HexColor("#2c3e50")))
    elements.append(PageBreak())
    return elements


# ─────────────────────────────────────────────
# TABLE OF CONTENTS
# ─────────────────────────────────────────────

def build_toc(toc_entries, styles):
    elements = []
    elements.append(Paragraph("Table of Contents", styles["toc_heading"]))
    elements.append(HRFlowable(width="100%", thickness=0.5,
                               color=colors.HexColor("#bdc3c7")))
    elements.append(Spacer(1, 8))

    for entry, level in toc_entries:
        indent = 0 if level == "h1" else (10 if level == "h2" else 20)
        size = 11 if level == "h1" else (10 if level == "h2" else 9)
        bold = "b" if level == "h1" else ""
        text = f"<{bold}>{escape_xml(entry)}</{bold}>" if bold else escape_xml(entry)
        style = ParagraphStyle(
            f"toc_{level}",
            fontName="Helvetica-Bold" if level == "h1" else "Helvetica",
            fontSize=size,
            textColor=colors.HexColor("#2980b9"),
            leftIndent=indent,
            spaceAfter=4,
        )
        elements.append(Paragraph(text, style))

    elements.append(PageBreak())
    return elements


# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────

def convert(notebook_path, output_path):
    # Load notebook
    with open(notebook_path, "r", encoding="utf-8") as f:
        nb = nbformat.read(f, as_version=4)

    styles = build_styles()
    toc = []
    body_elements = []

    # Process cells
    for cell in nb.cells:
        source = "".join(cell.source)
        if not source.strip():
            continue

        if cell.cell_type == "markdown":
            body_elements += parse_markdown(source, styles, toc)
            body_elements.append(Spacer(1, 6))

        elif cell.cell_type == "code":
            body_elements += render_code_cell(source, styles)
            outputs = cell.get("outputs", [])
            body_elements += render_outputs(outputs, styles)
            body_elements.append(Spacer(1, 8))

    # Get notebook title
    notebook_title = notebook_path.replace("\\", "/").split("/")[-1].replace(".ipynb", "")

    # Build PDF
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        rightMargin=0.75 * inch,
        leftMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
    )

    story = []
    story += build_title_page(notebook_title, styles)
    story += build_toc(toc, styles)
    story += body_elements

    doc.build(story, onFirstPage=make_header_footer(notebook_title),
              onLaterPages=make_header_footer(notebook_title))

    print(f"PDF successfully created: {output_path}")


# ─────────────────────────────────────────────
# ENTRY POINT
# ─────────────────────────────────────────────

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python nb2pdf_agent.py <notebook.ipynb> <output.pdf>")
        sys.exit(1)

    notebook_path = sys.argv[1]
    output_path = sys.argv[2]
    convert(notebook_path, output_path)