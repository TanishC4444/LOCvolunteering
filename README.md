<div align="center">
<img src="https://images.unsplash.com/photo-1568667256531-7d5ac92eaa7a?auto=format&fit=crop&w=1800&h=600&q=82" alt="Historical documents moving through image enhancement, OCR, comparison, and human review" width="100%" />
<sub>Real photography by <a href="https://unsplash.com/photos/assorted-books-ZtI4l8EvyUw">Emil Widlund on Unsplash</a>.</sub>

# Library of Congress OCR Review Automation
### Image enhancement, OCR confidence, and assisted review for historical transcription workflows.

![Python](https://img.shields.io/badge/Python-Automation-3776AB?style=flat-square&logo=python&logoColor=white)
![OCR](https://img.shields.io/badge/OCR-Tesseract-0F766E?style=flat-square)
![Vision](https://img.shields.io/badge/Vision-OpenCV-5C3EE8?style=flat-square&logo=opencv&logoColor=white)
![Browser](https://img.shields.io/badge/Browser-Selenium-43B02A?style=flat-square&logo=selenium&logoColor=white)

[Workflow](#assisted-review-workflow) · [Components](#core-components) · [Setup](#setup) · [Responsibility](#responsible-use)
</div>

---

## Overview

This research/automation project explores how OCR can assist historical-document transcription review. It combines browser automation, screenshot and image extraction, OpenCV preprocessing, Tesseract confidence analysis, spell correction, normalized-text similarity, session recovery, and deliberate rate limiting.

The repository includes a primary continuous-review experiment, a near-duplicate iteration, an XML-oriented strategy, and focused utilities for evaluating individual images, screenshot capture, spelling, and preprocessing configurations.

> [!IMPORTANT]
> OCR output is fallible—especially on handwriting and degraded scans. Use this only as a human-supervised accessibility/productivity aid and follow the Library of Congress platform's current rules. Do not rely on it for unattended approvals.

## Assisted review workflow

```mermaid
flowchart LR
    A["Historical scan"] --> B["Capture / extract image"]
    B --> C["Grayscale + threshold + resize"]
    C --> D["Tesseract OCR + confidence"]
    D --> E["Cleanup + spell correction"]
    E --> F["Compare with transcription"]
    F --> G{"Similarity / quality decision"}
    G --> H["Human-supervised approve"]
    G --> I["Reject, skip, or inspect"]
    H --> J["Rate limit + session log"]
    I --> J
```

## Core components

| Component | Responsibility |
|---|---|
| `WindowManager` | Browser-window state and recovery |
| `OCRAnalyzer` | OCR extraction and confidence-oriented analysis |
| `RateLimiter` | Bounds automated review pace |
| `SessionManager` | Session counters/state and operational recovery |
| preprocessing helpers | Grayscale, adaptive/binary thresholding, scaling, morphology, denoising |
| similarity helpers | Text cleanup, correction, and improved sequence comparison |

## Script guide

| Script | Use |
|---|---|
| `test.py` | Main continuous browser/OCR review experiment |
| `test2.py` | Later near-parallel iteration with expanded Selenium exceptions |
| `xmlstrat.py` | Alternative XML/browser review strategy |
| `pictureTest.py` | Compare OCR preprocessing approaches and results |
| `individualTest.py` | Enhance and recognize a single local image |
| `spellTest.py` | Spell-correction experiment |
| `sstest.py` | Screenshot-capture experiment |

## Setup

System dependencies:

```bash
# macOS
brew install tesseract

# Debian / Ubuntu
sudo apt-get install tesseract-ocr
```

Python environment:

```bash
git clone https://github.com/TanishC4444/LOCvolunteering.git
cd LOCvolunteering
python -m venv .venv
source .venv/bin/activate
python -m pip install selenium undetected-chromedriver pytesseract pillow opencv-python numpy requests textblob autocorrect pyautogui
```

Validate preprocessing on a local image before attempting browser automation:

```bash
python individualTest.py
# then compare configurations with:
python pictureTest.py
```

## Engineering notes

- Multiple preprocessing stages address contrast, scale, speckle noise, and broken character strokes.
- Similarity uses normalized text rather than raw OCR output.
- Browser automation includes window/session recovery and explicit element waits.
- The main scripts are research prototypes of ~1,600 lines with duplicated imports and implementation; modularization would materially improve safety and testing.
- No pinned dependency manifest or automated fixture suite currently exists.
- Browser selectors, site flows, and platform policy can change independently of this code.

## Skills demonstrated

Computer vision · OCR · browser automation · image morphology · fuzzy text comparison · rate limiting · resilient sessions · human-in-the-loop workflow design

## Resume-ready highlight

> Prototyped a human-supervised historical-document review assistant combining Selenium navigation, OpenCV preprocessing, Tesseract OCR/confidence analysis, spell correction, fuzzy transcription comparison, rate limiting, and session recovery.

## Responsible use

Preserve human review, respect platform terms and volunteer contribution policies, cap request/interaction rates, and verify every accepted transcription against the source image.

## License

No license file is currently included.

