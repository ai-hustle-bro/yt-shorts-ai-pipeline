"""Section text → wav via local VOICEVOX HTTP API.

Assumes VOICEVOX engine running on http://127.0.0.1:50021. Free & local; the
JP voice library is the main draw. Swap for ElevenLabs / Coqui / OpenAI TTS
if you need English or different voices.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()

DEFAULT_URL = os.environ.get("VOICEVOX_URL", "http://127.0.0.1:50021")
DEFAULT_SPEAKER = int(os.environ.get("VOICEVOX_SPEAKER_ID", "13"))


def synthesize_one(text: str, output_path: Path, speaker_id: int = DEFAULT_SPEAKER,
                   url: str = DEFAULT_URL,
                   speed_scale: float = 1.0,
                   pitch_scale: float = 0.0,
                   intonation_scale: float = 1.0) -> Path:
    """1) /audio_query → 2) /synthesis → bytes wav."""
    aq = requests.post(f"{url}/audio_query",
                       params={"text": text, "speaker": speaker_id}, timeout=30)
    aq.raise_for_status()
    query = aq.json()
    query["speedScale"] = speed_scale
    query["pitchScale"] = pitch_scale
    query["intonationScale"] = intonation_scale

    syn = requests.post(f"{url}/synthesis",
                        params={"speaker": speaker_id}, json=query, timeout=60)
    syn.raise_for_status()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(syn.content)
    return output_path


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--script", required=True)
    p.add_argument("--output-dir", default="out/audio")
    p.add_argument("--speaker", type=int, default=DEFAULT_SPEAKER)
    p.add_argument("--speed", type=float, default=1.0)
    args = p.parse_args()

    script = json.loads(Path(args.script).read_text(encoding="utf-8"))
    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    for sec in script["sections"]:
        target = out_dir / f"section_{sec['n']:02d}.wav"
        if target.exists():
            print(f"skip {target.name}")
            continue
        print(f"synthesizing section {sec['n']} (speaker={args.speaker})")
        synthesize_one(sec["body"], target, args.speaker, speed_scale=args.speed)
        print(f"  -> {target} ({target.stat().st_size // 1024}KB)")

    print(f"done, {len(list(out_dir.glob('section_*.wav')))} wavs in {out_dir}")


if __name__ == "__main__":
    main()
