"""Single-command orchestration: topic → mp4 (optionally → YouTube).

Calls each stage in order. Skips stages whose outputs already exist (idempotent).

Usage:
    python main.py --topic "TSMC の最先端ノード解説" --output out/sample.mp4
    python main.py --topic "..." --upload --title "..." --privacy unlisted
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


def run(cmd: list[str]):
    print(f"\n$ {' '.join(cmd)}")
    r = subprocess.run(cmd)
    if r.returncode != 0:
        print(f"failed at step: {cmd[0]}", file=sys.stderr)
        sys.exit(r.returncode)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--topic", required=True)
    p.add_argument("--sections", type=int, default=5)
    p.add_argument("--model", default="claude-sonnet-4-5")
    p.add_argument("--style", default="modern flat illustration, vibrant colors",
                   help="image style suffix")
    p.add_argument("--speaker", type=int, default=13, help="VOICEVOX speaker id")
    p.add_argument("--output", default="out/final.mp4")
    p.add_argument("--upload", action="store_true")
    p.add_argument("--title", help="YouTube title (required if --upload)")
    p.add_argument("--description", default="")
    p.add_argument("--tags", default="ai,shorts")
    p.add_argument("--privacy", default="private", choices=["private", "unlisted", "public"])
    args = p.parse_args()

    out_root = Path(args.output).parent
    script_path = out_root / "script.json"
    images_dir = out_root / "images"
    audio_dir = out_root / "audio"
    clips_dir = out_root / "clips"

    # 1. Script
    if not script_path.exists():
        run([sys.executable, "generate_script.py", "--topic", args.topic,
             "--sections", str(args.sections), "--model", args.model,
             "--output", str(script_path)])

    # 2. Images
    run([sys.executable, "generate_image.py", "--script", str(script_path),
         "--output-dir", str(images_dir), "--style", args.style])

    # 3. Audio
    run([sys.executable, "text_to_speech.py", "--script", str(script_path),
         "--output-dir", str(audio_dir), "--speaker", str(args.speaker)])

    # 4. Compose
    run([sys.executable, "compose_video.py", "--script", str(script_path),
         "--images-dir", str(images_dir), "--audio-dir", str(audio_dir),
         "--clips-dir", str(clips_dir), "--output", args.output])

    print(f"\n✓ final video: {args.output}")

    # 5. Optional upload
    if args.upload:
        if not args.title:
            print("--title required when --upload", file=sys.stderr)
            sys.exit(2)
        run([sys.executable, "upload_youtube.py", "--video", args.output,
             "--title", args.title, "--description", args.description,
             "--tags", args.tags, "--privacy", args.privacy])


if __name__ == "__main__":
    main()
