"""Images + per-section wavs → final mp4 with Ken Burns + audio + subtitles via ffmpeg.

The Ken Burns effect (slow pan + zoom) hides the static-image AI look slightly,
but won't fool a viewer in 2026 — see README.
"""
from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path


WIDTH, HEIGHT = 1080, 1920  # vertical 9:16
KEN_BURNS_FILTER = (
    "scale=1500:2666,"  # oversample so we can pan inside
    f"zoompan=z='min(zoom+0.001,1.3)':d={{frames}}:x='iw/2-(iw/zoom/2)':"
    "y='ih/2-(ih/zoom/2)':"
    f"s={WIDTH}x{HEIGHT}:fps=30,format=yuv420p"
)


def probe_duration(audio_path: Path) -> float:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(audio_path)],
        capture_output=True, text=True, check=True,
    )
    return float(r.stdout.strip())


def make_clip(image_path: Path, audio_path: Path, output_path: Path,
              subtitle_text: str) -> Path:
    """Render a single section: image + ken burns + audio + burned subtitle."""
    duration = probe_duration(audio_path)
    frames = int(duration * 30)
    vf = KEN_BURNS_FILTER.format(frames=frames)
    # Escape subtitle for ffmpeg drawtext
    escaped = subtitle_text.replace("'", r"\'").replace(":", r"\:")
    drawtext = (
        f",drawtext=text='{escaped}':"
        f"fontfile='C\\:/Windows/Fonts/yumin.ttf':"  # adjust to your font
        f"fontcolor=white:fontsize=56:"
        f"borderw=4:bordercolor=black:"
        f"x=(w-text_w)/2:y=h-200"
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["ffmpeg", "-y", "-loop", "1", "-i", str(image_path),
         "-i", str(audio_path),
         "-vf", vf + drawtext,
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30",
         "-c:a", "aac", "-b:a", "192k",
         "-shortest", "-t", str(duration),
         str(output_path)],
        check=True,
    )
    return output_path


def concat_clips(clip_paths: list[Path], output_path: Path) -> Path:
    """Concat all section clips with ffmpeg concat demuxer."""
    list_file = output_path.parent / "_concat.txt"
    list_file.write_text(
        "\n".join(f"file '{p.resolve().as_posix()}'" for p in clip_paths),
        encoding="utf-8",
    )
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0",
         "-i", str(list_file), "-c", "copy", str(output_path)],
        check=True,
    )
    return output_path


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--script", required=True)
    p.add_argument("--images-dir", default="out/images")
    p.add_argument("--audio-dir", default="out/audio")
    p.add_argument("--output", default="out/final.mp4")
    p.add_argument("--clips-dir", default="out/clips")
    args = p.parse_args()

    script = json.loads(Path(args.script).read_text(encoding="utf-8"))
    clips_dir = Path(args.clips_dir)
    clips_dir.mkdir(parents=True, exist_ok=True)

    clip_paths = []
    for sec in script["sections"]:
        n = sec["n"]
        img = Path(args.images_dir) / f"section_{n:02d}.png"
        aud = Path(args.audio_dir) / f"section_{n:02d}.wav"
        clip = clips_dir / f"section_{n:02d}.mp4"
        if not img.exists() or not aud.exists():
            print(f"skip section {n} (missing img or audio)")
            continue
        if not clip.exists():
            print(f"rendering clip {n}")
            make_clip(img, aud, clip, sec["body"][:80])
        clip_paths.append(clip)

    if not clip_paths:
        print("no clips to concat")
        return

    final = Path(args.output)
    final.parent.mkdir(parents=True, exist_ok=True)
    concat_clips(clip_paths, final)
    print(f"done -> {final} ({final.stat().st_size // 1024 // 1024}MB)")


if __name__ == "__main__":
    main()
