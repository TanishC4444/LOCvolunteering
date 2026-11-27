> Detailed project notes. Current setup and verification status are in the root README.

![Historical documents moving through image enhancement, OCR, comparison, and human review](https://images.unsplash.com/photo-1568667256531-7d5accdb2eaa?auto=format&fit=crop&w=1800&h=600&q=82)
*Real photography by [Emil Widlund on Unsplash](https://unsplash.com/photos/assorted-books-ZtI4l8EvyUw).*

# Library of Congress OCR Review Automation

### Image enhancement, OCR confidence, and assisted review for historical transcription workflows.

![Python](https://img.shields.io/badge/Python-Automation-3776AB?style=flat-square&logo=python&logoColor=white)
![OCR](https://img.shields.io/badge/OCR-Tesseract-0F766E?style=flat-square)
![Vision](https://img.shields.io/badge/Vision-OpenCV-5C3EE8?style=flat-square&logo=opencv&logoColor=white)
![Browser](https://img.shields.io/badge/Browser-Selenium-43B02A?style=flat-square&logo=selenium&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-blue?style=flat-square)

[Purpose](#purpose) · [Workflow](#assisted-review-workflow) · [Components](#core-components) · [Setup](#setup) · [Responsibility](#responsible-use) · [Roadmap](#future-growth)

---

## Overview

This research/automation project explores how OCR can assist historical-document transcription review. It combines browser automation, screenshot and image extraction, OpenCV preprocessing, Tesseract confidence analysis, spell correction, normalized-text similarity, session recovery, and deliberate rate limiting.

The repository includes a primary continuous-review experiment, a near-duplicate iteration, an XML-oriented strategy, and focused utilities for evaluating individual images, screenshot capture, spelling, and preprocessing configurations.

> **Important:** OCR output is fallible — especially on handwriting and degraded scans. Use this only as a human-supervised accessibility/productivity aid and follow the Library of Congress platform's current rules. Do not rely on it for unattended approvals.

## Purpose

This is a **personal computer-vision and OCR exploration project** — it has no formal affiliation with the Library of Congress or its "By the People" crowdsourced transcription program. It was built to answer a technical curiosity: how far can image preprocessing, OCR confidence scoring, and fuzzy text matching go toward helping a human reviewer decide whether a machine-read transcription of a historical document actually matches the source?

The project deliberately touches a full pipeline — capture, clean, read, compare, decide — rather than a single isolated technique, because that end-to-end shape is closer to how a real review-assistance tool would need to work.

## Why it stands out

- **No paid OCR API required.** The entire pipeline runs on the free, open-source Tesseract engine plus OpenCV preprocessing — no per-page cloud OCR billing.
- **Confidence-aware, not just text-out.** Rather than trusting raw OCR output blindly, the system scores confidence and compares against normalized text before ever suggesting an action.
- **Deliberately human-in-the-loop.** Every design choice — rate limiting, session recovery, explicit approve/reject decision points — keeps a person in control instead of auto-approving anything.
- **Multiple preprocessing strategies compared side-by-side**, not just one "best guess" pipeline, letting you see which combination of grayscale/threshold/denoise actually improves recognition.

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

**In plain terms:** the script grabs an image of an old document, cleans it up (think: converting to black-and-white and sharpening it so text stands out), then runs OCR software to guess what the text says, along with a confidence score for that guess. It then spell-checks and cleans that guess, and compares it against the transcription already on the page. If they look close enough, it's marked for human approval — if not, it's flagged for a person to look at more closely. Every step is logged, and the whole thing runs at a deliberately slow pace so it never behaves like a bot hammering a website.

## Core components

| Component             | Responsibility                                                          |
| --------------------- | ------------------------------------------------------------------------ |
| `WindowManager`       | Browser-window state and recovery                                       |
| `OCRAnalyzer`         | OCR extraction and confidence-oriented analysis                         |
| `RateLimiter`         | Bounds automated review pace                                            |
| `SessionManager`      | Session counters/state and operational recovery                         |
| preprocessing helpers | Grayscale, adaptive/binary thresholding, scaling, morphology, denoising |
| similarity helpers    | Text cleanup, correction, and improved sequence comparison              |

## Script guide

| Script              | Use                                                              |
| -------------------- | ----------------------------------------------------------------- |
| `test.py`           | Main continuous browser/OCR review experiment                   |
| `test2.py`          | Later near-parallel iteration with expanded Selenium exceptions |
| `xmlstrat.py`       | Alternative XML/browser review strategy                         |
| `pictureTest.py`    | Compare OCR preprocessing approaches and results                |
| `individualTest.py` | Enhance and recognize a single local image                      |
| `spellTest.py`      | Spell-correction experiment                                     |
| `sstest.py`         | Screenshot-capture experiment                                    |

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

**How to use it, step by step:**
1. Install Tesseract system-wide (see commands above) — the Python OCR library wraps this binary.
2. Set up the virtual environment and install dependencies.
3. Start with a single local image to validate preprocessing before touching browser automation:
   ```bash
   python individualTest.py
   ```
4. Compare preprocessing configurations against each other:
   ```bash
   python pictureTest.py
   ```
5. Only once preprocessing looks solid, try the fuller experiments (`test.py`, `test2.py`, `xmlstrat.py`) — and always supervise the browser session; nothing here should run unattended.

## Technical specifications, limits & capabilities

- Multiple preprocessing stages address contrast, scale, speckle noise, and broken character strokes.
- Similarity uses normalized text rather than raw OCR output.
- Browser automation includes window/session recovery and explicit element waits.
- The main scripts are research prototypes of ~1,600 lines with duplicated imports and implementation; modularization would materially improve safety and testing.
- No pinned dependency manifest or automated fixture suite currently exists.
- Browser selectors, site flows, and platform policy can change independently of this code.
- Handwriting and heavily degraded scans remain the hardest case for OCR confidence — expect more false rejections there than on clean typeset text.

## Impact

This is a personal learning project, not a deployed tool — it has not been used against the live Library of Congress platform in production and has no formal partnership or endorsement from the Library of Congress. Its value has been in building real, working intuition for computer vision preprocessing, OCR confidence scoring, and designing automation that keeps a human in the loop rather than replacing one.

## Future growth

```
Modularize      Split ~1,600-line prototypes into a clean, testable package
Dependencies    Add a pinned requirements.txt / lockfile
Testing         Build a fixture-based test suite with sample scanned images
Handwriting     Explore handwriting-specific OCR models beyond Tesseract's defaults
Confidence UI   Build a small review dashboard instead of console-only output
```

## Skills demonstrated

Computer vision · OCR · browser automation · image morphology · fuzzy text comparison · rate limiting · resilient sessions · human-in-the-loop workflow design

## Resume-ready highlight

> Prototyped a human-supervised historical-document review assistant combining Selenium navigation, OpenCV preprocessing, Tesseract OCR/confidence analysis, spell correction, fuzzy transcription comparison, rate limiting, and session recovery.

## Responsible use

Preserve human review, respect platform terms and volunteer contribution policies, cap request/interaction rates, and verify every accepted transcription against the source image.

## License

MIT — see [LICENSE](../LICENSE).
