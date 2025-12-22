# LOC Volunteering - Historical Document OCR & Review Automation

An automated OCR (Optical Character Recognition) system designed to transcribe and review historical documents from the Library of Congress crowd-sourcing platform. This tool uses image preprocessing, text extraction, spell-checking, and automated similarity comparison to streamline the document review process.

## 🎯 Overview

This project automates the review and transcription of historical documents by:
- Capturing screenshots of documents
- Applying advanced image preprocessing techniques
- Extracting text using OCR (Tesseract)
- Correcting spelling errors automatically
- Comparing transcriptions with OCR results
- Automatically approving or rejecting submissions based on similarity scores

## ✨ Features

- **Advanced Image Preprocessing**: Multiple enhancement techniques including adaptive thresholding, noise removal, and scaling
- **High-Quality OCR**: Uses Tesseract with confidence scoring and multiple preprocessing strategies
- **Automatic Spell Correction**: Integrates autocorrect functionality using frequency dictionaries
- **Comprehensive Testing**: Tests multiple image enhancement parameters to find optimal OCR results
- **Automated Browser Control**: Selenium-based automation for the LOC website
- **Rate Limiting**: Built-in rate limiting (4 reviews per minute) to avoid overwhelming the server
- **Detailed Logging**: Session logs, comparison logs, and OCR statistics
- **Batch Processing**: Continuous review mode for processing multiple documents

## 📋 Requirements

### Python Version
- Python 3.7+

### Dependencies

```bash
# Core OCR and Image Processing
pip install pytesseract
pip install opencv-python
pip install Pillow
pip install numpy

# Spell Checking
pip install autocorrect
pip install symspellpy
pip install textblob

# Web Automation
pip install undetected-chromedriver
pip install selenium
pip install pyautogui

# Utilities
pip install requests
```

### System Requirements

**Tesseract OCR** must be installed on your system:
- **macOS**: `brew install tesseract`
- **Linux**: `sudo apt-get install tesseract-ocr`
- **Windows**: Download from [GitHub releases](https://github.com/UB-Mannheim/tesseract/wiki)

## 🚀 Quick Start

1. **Clone the repository**
```bash
git clone https://github.com/TanishC4444/LOCvolunteering.git
cd LOCvolunteering
```

2. **Install dependencies**
```bash
pip install -r requirements.txt
```

3. **Run the main automation script**
```bash
python test.py
```

4. **Log in to LOC** when prompted, then select your review mode:
   - Option 1: Single review
   - Option 2: Continuous review (specify number of documents)

## 📁 File Structure

### Main Scripts

- **`test.py`** - Main automation script with comprehensive OCR and review functionality
- **`test2.py`** - Alternative version with custom URL support
- **`individualTest.py`** - Standalone OCR testing on individual images
- **`pictureTest.py`** - Comprehensive OCR testing with multiple preprocessing techniques
- **`spellTest.py`** - Spell-checking functionality using SymSpell
- **`sstest.py`** - High-quality screenshot capture utility (macOS)
- **`xmlstrat.py`** - XML-based review strategy implementation

### Resources

- **`frequency_dictionary_en_82_765.txt`** - English word frequency dictionary for spell-checking (82,765 entries)

## 🔧 Usage

### Individual Image Testing

Test OCR on a single image with enhancement:

```bash
python individualTest.py
```

Place your test image as `test.png` in the project directory. The script will:
- Enhance the image using adaptive thresholding
- Remove noise and artifacts
- Scale the image for better OCR
- Extract and autocorrect text
- Display original, cleaned, and corrected versions

### Comprehensive OCR Testing

Run extensive tests with multiple preprocessing combinations:

```bash
python pictureTest.py
```

This will test:
- 18 different enhancement methods
- 9 scale factors (0.5x to 4.0x)
- 12 binary threshold values
- 6 different OCR configurations

Results are ranked by text length and saved to `ocr_results.txt`.

### Automated Review Workflow

Run the full automation:

```bash
python test.py
```

**Workflow**:
1. Navigate to LOC crowd-sourcing page
2. Log in manually (prompted)
3. Select review mode (single or continuous)
4. For each document:
   - Check if textarea is empty
   - If empty and OCR confidence ≥60%, fill and submit
   - If not empty, extract existing transcription
   - Capture screenshot and run OCR
   - Compare similarity between transcription and OCR
   - Approve if similarity >5% or reject if lower
   - Navigate to next document

### Spell-Checking Test

Test the spell-checking functionality:

```bash
python spellTest.py
```

Demonstrates correction of common OCR errors using SymSpell with the frequency dictionary.

## ⚙️ Configuration

### OCR Settings

In `test.py` and `individualTest.py`:

```python
# Image preprocessing parameters
cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2)
cv2.resize(thresh, (width * 2, height * 2), interpolation=cv2.INTER_CUBIC)
cv2.threshold(scaled, 160, 255, cv2.THRESH_BINARY)
```

### Similarity Thresholds

Adjust approval criteria in `test.py`:

```python
# High confidence threshold
if (similarity > 0.3 and ocr_result['confidence'] > 30) or (len(transcribed_text) < 30):
    approve_transcription(driver)

# Low confidence threshold
elif (similarity > 0.05 and ocr_result['confidence'] > 20):
    approve_transcription(driver)
```

### Rate Limiting

Modify rate limits in `test.py`:

```python
rate_limiter = RateLimiter(max_reviews=4, time_window=60)  # 4 reviews per 60 seconds
```

## 📊 Output & Logging

### Session Logs

- **Main log**: `loc_review_session_YYYYMMDD_HHMMSS.log`
- **Comparison log**: `loc_comparison_details_YYYYMMDD_HHMMSS.json`

### Statistics Tracked

- Total documents processed
- Approval/rejection counts
- Empty textareas filled
- Average OCR confidence
- Average similarity scores
- Processing times

### Screenshot Archives

Enhanced OCR screenshots are saved with timestamps for debugging and verification.

## 🎨 Key Features Explained

### Image Preprocessing

The system applies multiple preprocessing techniques:

1. **Grayscale Conversion**: Converts RGB images to grayscale
2. **Adaptive Thresholding**: Handles varying lighting conditions
3. **Noise Removal**: Morphological operations remove black dots and artifacts
4. **Scaling**: 2-3x upscaling improves OCR accuracy
5. **Binary Thresholding**: Multiple threshold values tested

### Text Correction Pipeline

1. **Raw OCR Extraction**: Initial text extraction with confidence scores
2. **Special Character Removal**: Strips non-alphanumeric characters
3. **Whitespace Normalization**: Removes extra spaces
4. **Spell Correction**: Uses autocorrect with English language model
5. **Final Cleaning**: Prepares text for comparison

### Similarity Calculation

Multi-metric similarity analysis:
- **Word-based similarity** (80% weight): Set intersection/union
- **Sequence similarity** (10% weight): Sequential matching
- **Character similarity** (10% weight): Character-level matching

## 🤝 Contributing

This project was created for volunteering with the Library of Congress. Contributions are welcome!

## 📝 Notes

- **macOS Screenshot**: The `sstest.py` script uses macOS's native `screencapture` command for high-quality screenshots
- **Browser Compatibility**: Uses undetected-chromedriver to avoid detection
- **OCR Confidence**: Confidence threshold of 60% for automatic submissions
- **Manual Fallback**: System prompts for manual intervention when automation encounters issues

## 🔍 Troubleshooting

### Tesseract Not Found
```bash
# Set Tesseract path in your script
pytesseract.pytesseract.tesseract_cmd = r'/usr/local/bin/tesseract'
```

### Low OCR Accuracy
- Adjust preprocessing parameters in `individualTest.py`
- Use `pictureTest.py` to find optimal settings
- Check image quality and resolution

### Browser Automation Issues
- Ensure Chrome/Chromium is installed
- Update undetected-chromedriver: `pip install -U undetected-chromedriver`
- Check XPath selectors if website layout changes

## 📜 License

This project is open source and available for use in Library of Congress volunteering efforts.

## 🙏 Acknowledgments

- Library of Congress for the crowd-sourcing platform
- Tesseract OCR team
- Python OCR and image processing communities

---

**Made with ❤️ for preserving historical documents**
