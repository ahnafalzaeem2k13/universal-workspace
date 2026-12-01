#!/usr/bin/env python3
"""Verify a downloaded image against live Drive metadata and a saved SHA-256."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image

def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("image", type=Path)
    parser.add_argument("--expected-bytes", type=int, required=True)
    parser.add_argument("--expected-sha256", required=True)
    parser.add_argument("--width", type=int, default=4032)
    parser.add_argument("--height", type=int, default=3024)
    args = parser.parse_args()

    size = args.image.stat().st_size
    digest = sha256_file(args.image)
    with Image.open(args.image) as image:
        image.verify()
    with Image.open(args.image) as image:
        fmt, dimensions, mode = image.format, image.size, image.mode

    result = {
        "path": str(args.image),
        "bytes": size,
        "expected_bytes": args.expected_bytes,
        "size_match": size == args.expected_bytes,
        "sha256": digest,
        "sha256_match": digest.lower() == args.expected_sha256.lower(),
        "format": fmt,
        "dimensions": list(dimensions),
        "mode": mode,
        "dimensions_match": dimensions == (args.width, args.height),
    }
    result["verified"] = (
        result["size_match"] and result["sha256_match"]
        and result["dimensions_match"] and fmt == "JPEG"
    )
    print(json.dumps(result, separators=(",", ":")))
    return 0 if result["verified"] else 2

if __name__ == "__main__":
    raise SystemExit(main())
