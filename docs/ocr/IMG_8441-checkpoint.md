# Bengali OCR workflow — checkpoint

## What failed
The first OCR pass used a single low-resolution HEIC tile/preview, so its Bengali output was unreliable. The original HEIC is a tiled image and must be decoded as a complete image before OCR.

## Verified recovery
- Reassembled image size: 1898 × 570.
- Use a HEIF-aware decoder (for example, pillow-heif/libheif) rather than OCR on an extracted FFmpeg tile.
- Bengali Tesseract language data is available in the current execution environment.
- OCR was rerun on enlarged, contrast-adjusted crops with page segmentation modes 6, 7 and 11.
- OCR output is still imperfect; visually verify names and numbers against the image.

## Human-checked readable text from IMG_8441
- Heading: শ্রেণি : ৫ম (খ)
- School: ১১৬নং নবাবপুর মডেল সরকারি প্রাথমিক বিদ্যালয়
- Address: নবাবপুর, ময়মনসিংহ সদর, ময়মনসিংহ

Correction: the heading is a class label ("Class: 5 (খ)"), not "subject-based questions". This file stores the reusable method and transcription only; the private source image is not committed.

## Repeatable command
```bash
pip install pillow pytesseract pillow-heif
# Install Tesseract OCR plus Bengali traineddata (ben).
python bengali_ocr.py /path/to/input.heic --out-dir ocr-output
```

The script preserves the source and saves processed crops plus multiple OCR variants. OCR is a draft, not ground truth.
