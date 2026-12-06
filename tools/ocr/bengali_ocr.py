#!/usr/bin/env python3
"""Bengali document OCR helper.

Requirements:
  pip install pillow pytesseract pillow-heif
  Install Tesseract OCR and Bengali traineddata (ben).

Usage:
  python bengali_ocr.py input.heic --out-dir ocr-output

This script preserves the source file and writes OCR variants/crops to out-dir.
It does not claim OCR text is correct; compare the saved crops with the output.
"""
from __future__ import annotations

import argparse
from pathlib import Path
from PIL import Image, ImageEnhance, ImageOps, ImageFilter
import pytesseract

try:
    import pillow_heif  # noqa: F401
    pillow_heif.register_heif_opener()
except Exception:
    pass


def prep(image: Image.Image, scale: int = 2) -> Image.Image:
    image = ImageOps.grayscale(image)
    image = image.resize((image.width * scale, image.height * scale), Image.Resampling.LANCZOS)
    image = ImageOps.autocontrast(image, cutoff=1)
    image = ImageEnhance.Contrast(image).enhance(1.45)
    image = ImageEnhance.Sharpness(image).enhance(1.7)
    return image.filter(ImageFilter.UnsharpMask(radius=1.2, percent=120, threshold=3))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("image", type=Path)
    ap.add_argument("--out-dir", type=Path, default=Path("ocr-output"))
    ap.add_argument("--lang", default="ben+eng")
    args = ap.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)

    source = Image.open(args.image)
    source.load()
    source.convert("RGB").save(args.out_dir / "source-decoded.png")

    w, h = source.size
    zones = {
        "full": (0, 0, w, h),
        "heading": (0, 0, w, min(h, int(h * 0.48))),
        "school": (0, int(h * 0.38), w, min(h, int(h * 0.78))),
        "address": (0, int(h * 0.68), w, h),
    }
    report = [f"Input: {args.image}", f"Decoded size: {w}x{h}", f"Language: {args.lang}", ""]
    for name, bounds in zones.items():
        crop = source.crop(bounds)
        processed = prep(crop)
        processed.save(args.out_dir / f"{name}-processed.png")
        report.append(f"## {name}")
        for psm in (6, 7, 11):
            config = f"--oem 1 --psm {psm}"
            data = pytesseract.image_to_data(
                processed, lang=args.lang, config=config,
                output_type=pytesseract.Output.DICT,
            )
            words = [t for t in data["text"] if t.strip()]
            confs = [float(c) for t, c in zip(data["text"], data["conf"]) if t.strip() and c != "-1"]
            text = pytesseract.image_to_string(processed, lang=args.lang, config=config).strip()
            mean_conf = sum(confs) / len(confs) if confs else 0.0
            report.append(f"### psm={psm}, mean word confidence={mean_conf:.1f}")
            report.append(text or "[no text]")
            report.append("")
    (args.out_dir / "ocr-report.md").write_text("\n".join(report), encoding="utf-8")
    print(f"Wrote OCR variants and report to: {args.out_dir.resolve()}")


if __name__ == "__main__":
    main()
