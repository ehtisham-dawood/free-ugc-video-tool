#!/usr/bin/env python3
"""Generate UGC scenes JSON from product / pain / benefit.

Single product:
    python prepare.py --product "GlowSerum vitamin C serum" \
        --pain "dull, tired-looking skin" \
        --benefit "visibly brighter skin in 14 days" \
        --image images/glowserum.jpg --out scenes.json

Batch (up to 100+ products from CSV with product,pain,benefit,image columns):
    python prepare.py --csv products.csv --out-dir batch

Each scene contains a Wan2.2 image-to-video visual prompt, the voiceover
line for edge-tts (see voiceover.py) and a target duration in seconds.
No paid APIs are used.
"""

import argparse
import csv
import json
import re
import sys
from pathlib import Path


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug[:60] or "product"


def build_scenes(product: str, pain: str, benefit: str, image: str = "") -> dict:
    """Build a five-scene UGC script: hook, problem, demo, benefit, CTA."""
    product = product.strip()
    pain = pain.strip().rstrip(".")
    benefit = benefit.strip().rstrip(".")
    scenes = [
        {
            "id": 1,
            "name": "hook",
            "duration_seconds": 4,
            "visual_prompt": (
                f"Vertical UGC selfie video, a real person holding {product} "
                "close to the camera, bright natural window light, authentic "
                "handheld phone footage, slight camera shake, 9:16"
            ),
            "voiceover": f"Stop scrolling. If you struggle with {pain}, watch this.",
        },
        {
            "id": 2,
            "name": "problem",
            "duration_seconds": 5,
            "visual_prompt": (
                f"Vertical UGC video showing the frustration of {pain}, "
                "relatable everyday setting, natural light, handheld phone "
                "footage, 9:16"
            ),
            "voiceover": f"I tried everything for {pain}, and nothing worked.",
        },
        {
            "id": 3,
            "name": "demo",
            "duration_seconds": 6,
            "visual_prompt": (
                f"Close-up hands-on demo of {product} being used step by step, "
                "product label clearly visible, smooth slow motion, bright "
                "natural light, vertical 9:16"
            ),
            "voiceover": f"Then I found {product}. Here is how I use it every day.",
        },
        {
            "id": 4,
            "name": "benefit",
            "duration_seconds": 5,
            "visual_prompt": (
                f"Happy customer showing the result: {benefit}, smiling at "
                f"the camera while holding {product}, golden-hour light, "
                "authentic UGC style, vertical 9:16"
            ),
            "voiceover": f"The result? {benefit.capitalize()}. I was honestly surprised.",
        },
        {
            "id": 5,
            "name": "cta",
            "duration_seconds": 4,
            "visual_prompt": (
                f"Person pointing down at the link while holding {product}, "
                "energetic UGC selfie framing, bright light, vertical 9:16"
            ),
            "voiceover": "Tap the link below to try it yourself before it sells out.",
        },
    ]
    return {
        "product": product,
        "pain": pain,
        "benefit": benefit,
        "image": image,
        "aspect_ratio": "9:16",
        "resolution": "1080x1920",
        "video_model": "Wan2.2 image-to-video",
        "scenes": scenes,
    }


def write_scenes(data: dict, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {out_path} ({len(data['scenes'])} scenes for {data['product']!r})")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--product", help="Product name, e.g. 'GlowSerum vitamin C serum'")
    parser.add_argument("--pain", help="Pain point the product solves")
    parser.add_argument("--benefit", help="Main benefit / result")
    parser.add_argument("--image", default="", help="Path to the product image for Wan2.2 image-to-video")
    parser.add_argument("--out", default="scenes.json", help="Output scenes JSON (single mode)")
    parser.add_argument("--csv", help="CSV file with product,pain,benefit,image columns (batch mode)")
    parser.add_argument("--out-dir", default="batch", help="Output folder for batch mode")
    args = parser.parse_args()

    if args.csv:
        with open(args.csv, newline="", encoding="utf-8-sig") as handle:
            rows = list(csv.DictReader(handle))
        if not rows:
            print("CSV has no product rows.", file=sys.stderr)
            return 1
        for index, row in enumerate(rows, start=1):
            missing = [key for key in ("product", "pain", "benefit") if not (row.get(key) or "").strip()]
            if missing:
                print(f"Skipping row {index}: missing {', '.join(missing)}", file=sys.stderr)
                continue
            data = build_scenes(row["product"], row["pain"], row["benefit"], (row.get("image") or "").strip())
            folder = Path(args.out_dir) / f"{index:03d}-{slugify(row['product'])}"
            write_scenes(data, folder / "scenes.json")
        print(f"Batch complete: {len(rows)} product row(s) processed into {args.out_dir}/")
        return 0

    if not (args.product and args.pain and args.benefit):
        parser.error("single mode needs --product, --pain and --benefit (or use --csv for batch mode)")
    write_scenes(build_scenes(args.product, args.pain, args.benefit, args.image), Path(args.out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
