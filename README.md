# LOC Volunteering OCR Automation

An automated Python workflow for transcribing and reviewing historical documents from the Library of Congress crowd-sourcing platform.

## Overview

The project combines image preprocessing, Tesseract OCR, spell correction, similarity scoring, and browser automation to streamline document-review workflows. It also provides standalone tools for evaluating OCR preprocessing strategies.

## Features

- Screenshot capture and image preprocessing
- Tesseract OCR with confidence scoring
- Spell correction using dictionary-based tools
- OCR and transcription similarity analysis
- Selenium browser automation
- Batch review workflows
- Rate limiting and detailed logs

## Prerequisites

- Python 3.7+
- Google Chrome/Chromium for browser automation
- Tesseract OCR

Install Tesseract on macOS with Homebrew:

```bash
brew install tesseract
```

On Debian/Ubuntu:

```bash
sudo apt-get install tesseract-ocr
```

## Installation

```bash
git clone https://github.com/TanishC4444/LOCvolunteering.git
cd LOCvolunteering
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
```

## Quick Start

```bash
python test.py
```

Follow the prompts to select a single-document or continuous review workflow.

## Useful Scripts

| Script | Purpose |
|---|---|
| `test.py` | Main automation workflow |
| `individualTest.py` | OCR testing for one image |
| `pictureTest.py` | Compare OCR preprocessing configurations |
| `spellTest.py` | Test spell correction |
| `sstest.py` | Screenshot capture utility |
| `xmlstrat.py` | XML-based review strategy |

## Configuration

OCR preprocessing, similarity thresholds, and rate limits are configured in the relevant Python scripts. Keep credentials and session-specific data out of source control.

## Testing

Use the standalone OCR and spell-check scripts to validate changes. `pictureTest.py` can be used to compare preprocessing configurations before changing production automation.

## Responsible Use

Use the automation only in accordance with the Library of Congress platform's rules and rate limits. Review automated decisions where appropriate before relying on them for submissions.

## License

No separate open-source license is currently specified in the repository.

## Acknowledgments

- Library of Congress
- Tesseract OCR
- Python image-processing and browser-automation communities
