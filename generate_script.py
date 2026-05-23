"""Topic → narration script via Claude API.

Splits a 200-400 word script into [SECTION] blocks so each section gets its
own image + audio in downstream stages. Default model is claude-sonnet-4-5
(quality), swap MODEL or pass --model claude-haiku-4-5 to cut cost ~10x.
"""
from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path

from anthropic import Anthropic
from dotenv import load_dotenv

load_dotenv()

MODEL_DEFAULT = "claude-sonnet-4-5"

PROMPT = """あなたは AI ナレーション動画の台本ライターです。トピックから {sections} セクションの YouTube Shorts 用ナレーション (60-90 秒、200-400 字) を書いてください。

## トピック
{topic}

## 出力仕様
- 各セクションは `[SECTION N: 見出し]` で始まる
- セクション本文は 40-70 字、視覚的に印象的なシーンが思い浮かぶ表現を使う
- 全体で 200-400 字、敬語・客観的トーン、誇張禁止
- 最後のセクションは 1 文の問いかけ or 余韻で締める

## 出力例
[SECTION 1: 導入]
TSMC のアリゾナ工場、第 2 棟が稼働開始。
[SECTION 2: 背景]
US CHIPS 法の補助金 65 億ドルが背景にあります。
[SECTION 3: 影響]
3nm の量産が米国内で可能になる初の事例です。
[SECTION 4: 締め]
日本のラピダスとの開発競争はどうなるか?

それでは台本を書いてください。"""


def parse_sections(script_text: str) -> list[dict]:
    """Split `[SECTION N: title]\\nbody` blocks into list of {title, body}."""
    pattern = re.compile(r"\[SECTION\s+(\d+):\s*([^\]]+)\]\s*\n(.+?)(?=\n\[SECTION|\Z)",
                         re.DOTALL)
    out = []
    for m in pattern.finditer(script_text):
        out.append({
            "n": int(m.group(1)),
            "title": m.group(2).strip(),
            "body": m.group(3).strip(),
        })
    return out


def generate(topic: str, sections: int = 5, model: str = MODEL_DEFAULT) -> dict:
    client = Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    resp = client.messages.create(
        model=model, max_tokens=1500,
        messages=[{"role": "user",
                   "content": PROMPT.format(topic=topic, sections=sections)}],
    )
    raw = resp.content[0].text.strip()
    parsed = parse_sections(raw)
    return {
        "topic": topic, "model": model, "raw": raw, "sections": parsed,
        "section_count": len(parsed),
        "total_chars": sum(len(s["body"]) for s in parsed),
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--topic", required=True)
    p.add_argument("--sections", type=int, default=5)
    p.add_argument("--model", default=MODEL_DEFAULT)
    p.add_argument("--output", default="out/script.json")
    args = p.parse_args()

    result = generate(args.topic, args.sections, args.model)
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text(json.dumps(result, ensure_ascii=False, indent=2),
                                  encoding="utf-8")
    print(f"wrote {args.output} ({result['section_count']} sections, "
          f"{result['total_chars']} chars)")


if __name__ == "__main__":
    main()
