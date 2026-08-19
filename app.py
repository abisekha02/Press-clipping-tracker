"""
Press Clipping Coverage Tracker
--------------------------------
An AI-powered tool for PR agencies to digitize, analyze, and report
on physical/scanned press clippings mentioning their clients.

Built by: Abisekha Melfin V
"""

import streamlit as st
from PIL import Image
import pandas as pd

from engine import process_clipping
from reports import build_pdf_report, build_excel_report

st.set_page_config(
    page_title="Press Clipping Coverage Tracker",
    page_icon="📰",
    layout="wide",
)

# ---------------------------------------------------------------------------
# Session state
# ---------------------------------------------------------------------------
if "clippings" not in st.session_state:
    st.session_state.clippings = []

# ---------------------------------------------------------------------------
# Sidebar — upload & process
# ---------------------------------------------------------------------------
with st.sidebar:
    st.title("📰 Coverage Tracker")
    st.caption("AI-powered press clipping analysis for PR teams")

    st.markdown("---")
    client_name = st.text_input("Client / Brand Name", placeholder="e.g. NexaTech Solutions")

    uploaded_file = st.file_uploader(
        "Upload a clipping (photo or scan)",
        type=["png", "jpg", "jpeg"],
    )

    process_btn = st.button("🔍 Process Clipping", type="primary", use_container_width=True)

    st.markdown("---")
    st.caption(
        "Pipeline: OCR extraction (Tesseract) → publication/date parsing → "
        "brand mention detection → sentiment analysis (VADER)."
    )

# ---------------------------------------------------------------------------
# Process a new clipping
# ---------------------------------------------------------------------------
if process_btn:
    if uploaded_file is None:
        st.sidebar.error("Please upload an image first.")
    else:
        with st.spinner("Running OCR and analysis..."):
            image = Image.open(uploaded_file)
            result = process_clipping(image, client_name=client_name)
            result["client_name"] = client_name or "Unspecified"
            result["thumbnail"] = image.copy()
            st.session_state.clippings.append(result)
        st.sidebar.success("Clipping processed and added to report.")

# ---------------------------------------------------------------------------
# Main area
# ---------------------------------------------------------------------------
st.title("Press Clipping Coverage Tracker")
st.caption(
    "Upload photographed or scanned press clippings. The app extracts text via OCR, "
    "identifies the publication and date, detects client mentions, and scores sentiment — "
    "then compiles everything into an exportable coverage report."
)

if not st.session_state.clippings:
    st.info("No clippings processed yet. Upload one from the sidebar to get started.")
    st.markdown("#### Try it with the included sample")
    st.caption("A synthetic test clipping is included in `sample_clippings/` for quick demoing.")
else:
    clippings = st.session_state.clippings

    # --- Summary metrics ---
    col1, col2, col3, col4 = st.columns(4)
    total = len(clippings)
    positive = sum(1 for c in clippings if c["sentiment_label"] == "Positive")
    neutral = sum(1 for c in clippings if c["sentiment_label"] == "Neutral")
    negative = sum(1 for c in clippings if c["sentiment_label"] == "Negative")

    col1.metric("Total Clippings", total)
    col2.metric("Positive", positive)
    col3.metric("Neutral", neutral)
    col4.metric("Negative", negative)

    st.markdown("---")

    # --- Export buttons ---
    ex_col1, ex_col2, _ = st.columns([1, 1, 3])
    pdf_buffer = build_pdf_report(clippings)
    excel_buffer = build_excel_report(clippings)

    ex_col1.download_button(
        "📄 Export PDF Report",
        data=pdf_buffer,
        file_name="press_coverage_report.pdf",
        mime="application/pdf",
        use_container_width=True,
    )
    ex_col2.download_button(
        "📊 Export Excel Report",
        data=excel_buffer,
        file_name="press_coverage_report.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
    )

    st.markdown("---")

    # --- Individual clipping cards ---
    for idx, c in enumerate(reversed(clippings)):
        real_idx = len(clippings) - idx
        sentiment_color = {
            "Positive": "🟢",
            "Neutral": "🟡",
            "Negative": "🔴",
            "N/A": "⚪",
        }[c["sentiment_label"]]

        with st.expander(
            f"{sentiment_color} #{real_idx} — {c['publication']}  |  {c['date_detected']}  |  {c['sentiment_label']}",
            expanded=(idx == 0),
        ):
            img_col, data_col = st.columns([1, 2])

            with img_col:
                st.image(c["thumbnail"], use_container_width=True, caption="Original clipping")

            with data_col:
                m1, m2, m3 = st.columns(3)
                m1.metric("Sentiment Score", c["sentiment_score"])
                m2.metric("OCR Confidence", f"{c['ocr_confidence']}%")
                m3.metric("Client Mentions", c["client_mentions_count"])

                if c["ocr_confidence"] < 70:
                    st.warning(
                        "⚠️ Low OCR confidence — recommend manually verifying the "
                        "extracted text below before including in client reports."
                    )

                st.markdown("**Detected Publication:** " + c["publication"])
                st.markdown("**Detected Date:** " + c["date_detected"])

                if c["client_mentions"]:
                    st.markdown("**Mention context:**")
                    for mention in c["client_mentions"][:3]:
                        st.markdown(f"> {mention.strip()}")

                with st.popover("View raw OCR text"):
                    st.text(c["raw_text"])

st.markdown("---")
st.caption(
    "⚙️ Built with Python, Tesseract OCR, VADER Sentiment Analysis, and Streamlit. "
    "Deployed as a portfolio project demonstrating applied computer vision + NLP for PR/media workflows."
)
