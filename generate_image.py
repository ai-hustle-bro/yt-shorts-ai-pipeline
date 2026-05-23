"""Script section → image via Replicate Flux Schnell.

Fast + cheap (~$0.003/image as of 2026-05). For better quality at higher
cost, swap MODEL_ID for "black-forest-labs/flux-dev" or
"black-forest-labs/flux-pro".
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import replicate
import requests
from dotenv import load_dotenv

load_dotenv()

MODEL_ID = "black-forest-labs/flux-schnell"
ASPECT_RATIO = "9:16"  # vertical for Shorts


def section_to_prompt(section: dict, style_suffix: str = "") -> str:
    """Build an image prompt from a script section. Keep it concrete + visual."""
    base = (f"Cinematic illustration of: {section['title']}. "
            f"Scene depicting: {section['body'][:100]}. "
            f"Vertical 9:16 composition.")
    if style_suffix:
        base += f" Style: {style_suffix}."
    # Avoid forcing text rendering — Flux is bad at it
    base += " No text, no words, no captions in the image."
    return base


def generate_one(prompt: str, output_path: Path) -> Path:
    output = replicate.run(
        MODEL_ID,
        input={
            "prompt": prompt,
            "aspect_ratio": ASPECT_RATIO,
            "num_outputs": 1,
            "output_format": "png",
            "output_quality": 90,
        },
    )
    # Replicate returns a list of URLs (or FileOutput objects in some SDK versions)
    url = output[0] if isinstance(output, list) else output
    if hasattr(url, "url"):  # newer SDK FileOutput
        url = url.url
    r = requests.get(str(url), timeout=60)
    r.raise_for_status()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(r.content)
    return output_path


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--script", required=True, help="path to script.json from generate_script.py")
    p.add_argument("--output-dir", default="out/images")
    p.add_argument("--style", default="modern flat illustration, vibrant colors",
                   help="style suffix appended to every prompt for consistency")
    args = p.parse_args()

    script = json.loads(Path(args.script).read_text(encoding="utf-8"))
    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    for sec in script["sections"]:
        prompt = section_to_prompt(sec, args.style)
        target = out_dir / f"section_{sec['n']:02d}.png"
        if target.exists():
            print(f"skip {target.name} (exists)")
            continue
        print(f"generating section {sec['n']}: {sec['title']}")
        generate_one(prompt, target)
        print(f"  -> {target}")

    print(f"done, {len(list(out_dir.glob('section_*.png')))} images in {out_dir}")


if __name__ == "__main__":
    main()
