# 📰 Press Clipping Coverage Tracker

An AI-powered tool that lets PR agencies photograph or scan physical press
clippings and instantly get an organized, sentiment-scored coverage report —
no manual transcription required.

**Live demo:** _[add your deployed Streamlit URL here]_
**Video walkthrough:** _[add your 5-minute demo video link here]_

---

## The Problem

PR agencies still receive physical/scanned newspaper and magazine clippings
mentioning their clients — especially in markets like the UAE and India where
print media remains influential. Account teams currently read each clipping
manually, type up a summary, and manually judge whether coverage was
positive or negative. It's slow, inconsistent, and doesn't scale past a
handful of clippings a day.

## What This App Does

1. **Upload** a photo or scan of a press clipping.
2. **OCR extraction** (Tesseract) pulls the raw text out of the image, with
   image preprocessing (grayscale, contrast boost, sharpening, upscaling)
   to improve accuracy on imperfect photos.
3. **Metadata parsing** detects the publication name and article date using
   pattern matching against known publications and common date formats.
4. **Brand mention detection** finds every sentence referencing the client's
   name, so an account manager can see coverage in context.
5. **Sentiment analysis** (VADER) scores the clipping's tone as Positive,
   Neutral, or Negative — with a numeric confidence score.
6. **Report export** compiles every processed clipping into a client-ready
   PDF or Excel report with one click.

## How I Used AI

- Used an AI coding assistant (Claude) to scaffold the project architecture,
  write the OCR preprocessing pipeline, the metadata-extraction regex
  patterns, and the PDF/Excel report generator.
- AI helped me choose **VADER** over a heavier transformer-based sentiment
  model — a deliberate trade-off for this use case: VADER is deterministic,
  lexicon-based, and explainable, which matters when you need to justify to
  a client *why* a clipping was scored negative, versus a black-box model.
- AI-assisted debugging caught and helped fix a real runtime bug during
  testing (see "What I Verified" below).

## What Worked

- OCR pipeline achieved **95%+ confidence** on a clean scanned clipping and
  correctly extracted publication name, date, and every brand mention.
- Sentiment scoring correctly classified clearly positive/negative sample
  clippings without any manual tuning.
- The full pipeline — upload → OCR → parse → score → export — runs in
  under 3 seconds per clipping on a standard machine.

## What I Verified

- **I did not assume the AI-generated code worked** — I ran it against a
  test clipping and it initially crashed with an `AttributeError` inside
  the OCR confidence calculation (`pytesseract` returns integers, not
  strings, from certain API calls, which broke a `.isdigit()` check).
  I traced it, fixed the type handling, and re-ran the pipeline to confirm.
- I manually reviewed the raw OCR output against the source image and
  caught a real OCR misread: **"AI-powered" was read as "Al-powered"**
  (capital I misread as lowercase L) — a known, common OCR failure mode.
  This is why the app surfaces a **confidence score per clipping** and
  flags anything under 70% for manual review, instead of silently trusting
  every extraction.
- I cross-checked the sentiment score against my own reading of the sample
  article — a clearly promotional piece scored 0.97 (strongly positive),
  matching expectations.

## What I'd Improve

- **Multi-language support** — many UAE/India clippings are in Arabic or
  Hindi; Tesseract supports this but it needs language-pack configuration
  and testing.
- **Handwritten annotation detection** — some agencies scan clippings with
  handwritten notes in the margins; current OCR is tuned for printed text.
- **Confidence-weighted sentiment** — currently sentiment is scored
  independently of OCR confidence; a low-confidence extraction could
  silently produce a misleading sentiment score.
- **Bulk upload** — currently one clipping at a time; a real agency
  workflow would need batch processing of dozens of clippings at once.
- **Publication list expansion** — the known-publications list is a small
  seed list for this demo; production use would need a much larger,
  configurable database.

## Tech Stack

| Layer | Technology |
|---|---|
| OCR | Tesseract (via `pytesseract`) |
| Image preprocessing | Pillow |
| Sentiment analysis | VADER (`vaderSentiment`) |
| Report export | `fpdf2` (PDF), `openpyxl`/`pandas` (Excel) |
| UI / deployment | Streamlit |

## Running Locally

```bash
git clone <this-repo-url>
cd press-clipping-tracker

# System dependency (OCR engine)
sudo apt-get install tesseract-ocr

pip install -r requirements.txt
streamlit run app.py
```

A synthetic sample clipping is included in `sample_clippings/` for quick
testing without needing a real scanned document.

## Project Structure

```
press-clipping-tracker/
├── app.py              # Streamlit UI
├── engine.py            # OCR, parsing, sentiment pipeline
├── reports.py            # PDF/Excel report generation
├── requirements.txt
├── packages.txt         # system deps for Streamlit Cloud (tesseract)
├── sample_clippings/    # test images
└── README.md
```

---

Built by Abisekha Melfin V — [GitHub](https://github.com/abisekha02) · [Portfolio](https://abisekha-dev.netlify.app)
