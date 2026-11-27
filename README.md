# OCR Review Experiments

Image preprocessing, Tesseract OCR, and text-similarity experiments for historical transcription review. No affiliation with the Library of Congress.

## Get the source

```sh
git clone --filter=blob:none https://github.com/TanishC4444/LOCvolunteering.git
cd LOCvolunteering
```

## Try the offline comparison

```sh
python3 demo.py
```

This extracts the actual similarity helper from `test2.py` and compares synthetic text. It does not open a browser or submit a review. For image OCR, install Tesseract and run `tesseract image.png stdout`.

## Verified status

A synthetic image was read correctly by local Tesseract; the project's similarity helper returned 1.0 against the expected text. This demonstrates one clean fixture, not handwriting accuracy or a production evaluation.

## Project structure

`test.py` and `test2.py` contain review-automation experiments. `xmlstrat.py` explores XML extraction; smaller utilities exercise OCR and screenshots. The large scripts can take remote approval/rejection actions; they are not an offline demo or a human-confirmation interface. Those actions were not run during cleanup.

Keep this as an experimental source project. The next useful improvement is a separate offline OCR package with representative labeled images and an explicit manual review screen.

[Detailed project guide](docs/project-guide.md)
