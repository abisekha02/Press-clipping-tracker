"""
Press Clipping Coverage Tracker — Report Generation
Exports the collected coverage log to PDF and Excel formats.
"""

from io import BytesIO
from datetime import datetime

import pandas as pd
from fpdf import FPDF


def build_excel_report(clippings: list[dict]) -> BytesIO:
    rows = []
    for c in clippings:
        rows.append({
            "Processed At": c["processed_at"],
            "Client": c.get("client_name", ""),
            "Publication": c["publication"],
            "Date Detected": c["date_detected"],
            "Sentiment": c["sentiment_label"],
            "Sentiment Score": c["sentiment_score"],
            "Mentions Found": c["client_mentions_count"],
            "OCR Confidence (%)": c["ocr_confidence"],
            "Word Count": c["word_count"],
        })

    df = pd.DataFrame(rows)
    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Coverage Report")

        # Auto-fit column widths
        worksheet = writer.sheets["Coverage Report"]
        for i, col in enumerate(df.columns):
            max_len = max(df[col].astype(str).map(len).max(), len(col)) + 2
            worksheet.column_dimensions[chr(65 + i)].width = min(max_len, 45)

    buffer.seek(0)
    return buffer


class CoverageReportPDF(FPDF):
    def header(self):
        self.set_font("Helvetica", "B", 16)
        self.set_text_color(15, 52, 96)
        self.cell(0, 10, "Press Coverage Report", ln=True)
        self.set_font("Helvetica", "", 10)
        self.set_text_color(100, 100, 100)
        self.cell(0, 6, f"Generated {datetime.now().strftime('%Y-%m-%d %H:%M')}", ln=True)
        self.ln(4)
        self.set_draw_color(15, 52, 96)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(6)

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(150, 150, 150)
        self.cell(0, 10, f"Page {self.page_no()}", align="C")


def _safe(text: str) -> str:
    """FPDF's core fonts are Latin-1 only; strip characters it can't render."""
    return text.encode("latin-1", "replace").decode("latin-1")


def build_pdf_report(clippings: list[dict]) -> BytesIO:
    pdf = CoverageReportPDF()
    pdf.set_auto_page_break(auto=True, margin=20)
    pdf.add_page()

    # Summary block
    total = len(clippings)
    positive = sum(1 for c in clippings if c["sentiment_label"] == "Positive")
    neutral = sum(1 for c in clippings if c["sentiment_label"] == "Neutral")
    negative = sum(1 for c in clippings if c["sentiment_label"] == "Negative")

    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(20, 20, 20)
    pdf.cell(0, 8, f"Total Clippings Processed: {total}", ln=True)
    pdf.set_font("Helvetica", "", 11)
    pdf.set_text_color(0, 120, 0)
    pdf.cell(0, 7, f"Positive Coverage: {positive}", ln=True)
    pdf.set_text_color(120, 120, 0)
    pdf.cell(0, 7, f"Neutral Coverage: {neutral}", ln=True)
    pdf.set_text_color(180, 0, 0)
    pdf.cell(0, 7, f"Negative Coverage: {negative}", ln=True)
    pdf.ln(6)

    for idx, c in enumerate(clippings, start=1):
        pdf.set_text_color(15, 52, 96)
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 8, _safe(f"{idx}. {c['publication']}"), ln=True)

        pdf.set_font("Helvetica", "", 10)
        pdf.set_text_color(50, 50, 50)
        pdf.cell(0, 6, _safe(f"Date Detected: {c['date_detected']}"), ln=True)
        pdf.cell(0, 6, _safe(f"Sentiment: {c['sentiment_label']} (score: {c['sentiment_score']})"), ln=True)
        pdf.cell(0, 6, _safe(f"Client Mentions: {c['client_mentions_count']}  |  OCR Confidence: {c['ocr_confidence']}%"), ln=True)

        if c["client_mentions"]:
            pdf.set_font("Helvetica", "I", 9)
            pdf.set_text_color(80, 80, 80)
            snippet = c["client_mentions"][0][:220].replace("\n", " ")
            pdf.multi_cell(0, 5, _safe(f'"{snippet}..."'))

        pdf.ln(4)
        pdf.set_draw_color(220, 220, 220)
        pdf.line(10, pdf.get_y(), 200, pdf.get_y())
        pdf.ln(4)

    buffer = BytesIO()
    pdf_bytes = pdf.output(dest="S")
    if isinstance(pdf_bytes, str):
        pdf_bytes = pdf_bytes.encode("latin-1")
    buffer.write(pdf_bytes)
    buffer.seek(0)
    return buffer
