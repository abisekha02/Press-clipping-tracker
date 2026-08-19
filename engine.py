"""
Press Clipping Coverage Tracker — Core Engine
Handles OCR extraction, metadata parsing, and sentiment analysis
for scanned/photographed press clippings.
"""

import re
from datetime import datetime
from io import BytesIO

import pytesseract
from PIL import Image, ImageOps, ImageFilter
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

_analyzer = SentimentIntensityAnalyzer()

# ---------------------------------------------------------------------------
# 1. IMAGE PREPROCESSING
# ---------------------------------------------------------------------------
def preprocess_image(image: Image.Image) -> Image.Image:
    """
    Improve OCR accuracy on scanned/photographed newspaper clippings:
    grayscale -> contrast boost -> sharpen -> upscale if small.
    """
    img = image.convert("L")  # grayscale
    img = ImageOps.autocontrast(img, cutoff=2)
    img = img.filter(ImageFilter.SHARPEN)

    # Upscale small images — OCR accuracy drops sharply below ~150 DPI equivalent
    w, h = img.size
    if max(w, h) < 1200:
        scale = 1200 / max(w, h)
        img = img.resize((int(w * scale), int(h * scale)), Image.LANCZOS)

    return img


# ---------------------------------------------------------------------------
# 2. OCR EXTRACTION
# ---------------------------------------------------------------------------
def extract_text(image: Image.Image) -> dict:
    """
    Runs Tesseract OCR and returns both the extracted text and a
    confidence score, so the UI can flag low-confidence extractions
    for manual review (this is the "what you verified" story point).
    """
    processed = preprocess_image(image)

    raw_text = pytesseract.image_to_string(processed)

    data = pytesseract.image_to_data(processed, output_type=pytesseract.Output.DICT)
    confidences = [int(c) for c in data["conf"] if int(c) >= 0]
    avg_confidence = sum(confidences) / len(confidences) if confidences else 0.0

    return {
        "raw_text": raw_text.strip(),
        "avg_confidence": round(avg_confidence, 1),
        "word_count": len(raw_text.split()),
    }


# ---------------------------------------------------------------------------
# 3. METADATA EXTRACTION (publication, date, brand mentions)
# ---------------------------------------------------------------------------
MONTHS = (
    "January|February|March|April|May|June|July|August|"
    "September|October|November|December|"
    "Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec"
)

DATE_PATTERNS = [
    rf"\b({MONTHS})\s+\d{{1,2}},?\s+\d{{4}}\b",   # August 15, 2026
    rf"\b\d{{1,2}}\s+({MONTHS})\s+\d{{4}}\b",     # 15 August 2026
    r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b",         # 15/08/2026 or 15-08-26
]

# A small seed list of well-known publications — in production this would be
# a longer/configurable list, but this demonstrates the extraction logic.
KNOWN_PUBLICATIONS = [
    "Gulf News", "Khaleej Times", "The National", "Arabian Business",
    "Gulf Today", "Emirates 24/7", "Times of India", "The Hindu",
    "Economic Times", "Business Standard", "Reuters", "Bloomberg",
    "Forbes Middle East", "Zawya", "WAM",
]


def extract_publication(text: str) -> str | None:
    for pub in KNOWN_PUBLICATIONS:
        if pub.lower() in text.lower():
            return pub
    return None


def extract_date(text: str) -> str | None:
    for pattern in DATE_PATTERNS:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(0)
    return None


def extract_brand_mentions(text: str, client_name: str) -> list[str]:
    """
    Finds every sentence in the OCR text mentioning the client/brand name,
    so a PR account manager can see exact context of coverage.
    """
    if not client_name.strip():
        return []

    sentences = re.split(r"(?<=[.!?])\s+", text)
    mentions = [s.strip() for s in sentences if client_name.lower() in s.lower()]
    return mentions


# ---------------------------------------------------------------------------
# 4. SENTIMENT ANALYSIS
# ---------------------------------------------------------------------------
def analyze_sentiment(text: str) -> dict:
    """
    VADER is lexicon-based (not an LLM call) — deterministic, explainable,
    and fast, which matters for a PR tool where you need to justify
    *why* a clipping was scored positive/negative to a client.
    """
    if not text.strip():
        return {"label": "N/A", "compound": 0.0, "pos": 0.0, "neu": 0.0, "neg": 0.0}

    scores = _analyzer.polarity_scores(text)
    compound = scores["compound"]

    if compound >= 0.15:
        label = "Positive"
    elif compound <= -0.15:
        label = "Negative"
    else:
        label = "Neutral"

    return {
        "label": label,
        "compound": round(compound, 3),
        "pos": scores["pos"],
        "neu": scores["neu"],
        "neg": scores["neg"],
    }


# ---------------------------------------------------------------------------
# 5. FULL PIPELINE
# ---------------------------------------------------------------------------
def process_clipping(image: Image.Image, client_name: str = "") -> dict:
    """
    Runs the full pipeline end-to-end and returns a single structured
    record ready to be added to the coverage report.
    """
    ocr_result = extract_text(image)
    text = ocr_result["raw_text"]

    publication = extract_publication(text)
    date_found = extract_date(text)
    mentions = extract_brand_mentions(text, client_name)
    sentiment = analyze_sentiment(text)

    return {
        "processed_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "publication": publication or "Not detected — manual entry needed",
        "date_detected": date_found or "Not detected — manual entry needed",
        "client_mentions_count": len(mentions),
        "client_mentions": mentions,
        "sentiment_label": sentiment["label"],
        "sentiment_score": sentiment["compound"],
        "ocr_confidence": ocr_result["avg_confidence"],
        "word_count": ocr_result["word_count"],
        "raw_text": text,
    }
