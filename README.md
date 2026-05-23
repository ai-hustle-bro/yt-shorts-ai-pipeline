# yt-shorts-ai-pipeline

End-to-end Python pipeline that generates AI YouTube Shorts (and short-form long videos) from a single topic input. Stitches together:

1. **Script generation** — Claude API (`claude-sonnet-4-5` or `claude-haiku-4-5`) turns a topic into a 200-400 word narration with section breaks.
2. **Image generation** — Replicate Flux (or any SD/Flux endpoint) for one image per script section.
3. **Voice synthesis** — local VOICEVOX HTTP server (free, JP voice library — uses any speaker preset like `青山龍星` etc).
4. **Video composition** — ffmpeg stitches images with Ken Burns slow pan + zoom, overlays narration audio + burned-in subtitles.
5. **YouTube upload** — YouTube Data API v3 (optional final step).

Designed for solo operators running AI-narrated educational / explainer channels at scale (~$0.10-0.50 per 60s short).

## Why this exists

I documented the journey in a note article: ["AI YouTube 3 チャンネル並行運用して気づいた、敗因は『コスト渋ったこと』だった話"](https://note.com/) (link will go here after publish).

The short version: this pipeline produces *static-image* shorts. They cost almost nothing to run (~$0.10 per video) but viewers in 2026 spot AI-generated static slideshows within 5 seconds and bounce. The pipeline still has value for:

- Educational creators with strong scripts who don't need motion
- Personality-driven channels (the AI is the narrator persona)
- Niches where the topic itself carries the video (tech explainers, news commentary)

For motion-rich AI video, swap the image step for Replicate Seedance / Runway / Kling — see [`docs/upgrade_to_motion.md`](docs/upgrade_to_motion.md).

## Quick start

```bash
git clone https://github.com/ai-hustle-bro/yt-shorts-ai-pipeline.git
cd yt-shorts-ai-pipeline
python -m venv .venv && .venv/bin/activate    # or .venv\Scripts\activate on Windows
pip install -r requirements.txt
cp .env.example .env                          # then fill in your keys

# 1. Start VOICEVOX locally (separate terminal)
#    https://voicevox.hiroshiba.jp/  (or `docker run -p 50021:50021 voicevox/voicevox_engine`)

# 2. Run the full pipeline
python main.py --topic "TSMC の最先端ノード解説" --output out/sample.mp4
```

Resulting `out/sample.mp4` is a vertical 1080x1920 short with narration, images, and subtitles.

## Pipeline architecture

```
topic input
   │
   ▼
generate_script.py    ← Claude API → 200-400 word JP script with [SECTION] markers
   │
   ├──▶ generate_image.py  × N sections   ← Flux via Replicate API
   ├──▶ text_to_speech.py  × N sections   ← VOICEVOX local HTTP
   │
   ▼
compose_video.py      ← ffmpeg: Ken Burns pan + audio + subtitles
   │
   ▼
out/<slug>.mp4
   │
   ▼ (optional)
upload_youtube.py     ← YouTube Data API v3
```

## File-by-file

| File | What it does | LOC |
|---|---|---|
| `main.py` | Orchestrates the 5 stages, single-command entry point | ~80 |
| `generate_script.py` | Topic → script via Claude (Sonnet by default, Haiku for cost) | ~60 |
| `generate_image.py` | Script section → image via Replicate Flux | ~50 |
| `text_to_speech.py` | Section text → wav via local VOICEVOX HTTP | ~50 |
| `compose_video.py` | Images + audio + SRT → mp4 via ffmpeg (Ken Burns) | ~120 |
| `upload_youtube.py` | mp4 → YouTube via Data API v3 (optional) | ~60 |

Total ~420 lines of straight Python, no framework.

## Honest limits

- **Static images only**. Output looks like AI-generated slideshows because that's what it is. See README intro for motion-rich alternatives.
- **Japanese-only out of the box** (VOICEVOX is JP). For English, swap `text_to_speech.py` for ElevenLabs / Coqui / browser TTS.
- **No A/B testing** for thumbnails / titles — that's on the operator.
- **Cost estimates are point-in-time** (Claude pricing 2026-05): ~$0.05/script with Sonnet, ~$0.20-0.40 for 4-6 Flux images. Add YouTube API quota considerations.

## Cost reference (1 short, ~60s)

| Stage | Tool | Cost |
|---|---|---|
| Script (Sonnet 4.5) | Anthropic API | ~$0.05 |
| 6 images | Replicate Flux Schnell | ~$0.03 |
| Voice | VOICEVOX (local, free) | $0 |
| ffmpeg | local CPU | $0 |
| YouTube upload | Data API v3 | $0 (within free quota) |
| **Total per short** | | **~$0.08** |

For motion-rich version with Replicate Seedance per scene: ~$0.50-2.00 per short.

## License

MIT. Do whatever. No warranty.
