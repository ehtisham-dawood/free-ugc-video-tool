#!/usr/bin/env python3
"""Generate a free voiceover from scenes JSON using edge-tts.

    pip install edge-tts
    python voiceover.py --scenes scenes.json --out-dir audio --voice en-GB-SoniaNeural

Writes one MP3 per scene (audio/scene_01.mp3, ...) plus a combined
voiceover.mp3 with every scene line in order. edge-tts needs an internet
connection but no API key and no payment. List voices with:
    edge-tts --list-voices
"""

import argparse
import asyncio
import json
import sys
from pathlib import Path

try:
    import edge_tts
except ImportError:
    sys.exit("edge-tts is not installed. Run: pip install edge-tts")


async def synthesise(text: str, voice: str, rate: str, out_path: Path) -> None:
    communicate = edge_tts.Communicate(text, voice=voice, rate=rate)
    await communicate.save(str(out_path))
    print(f"Wrote {out_path}")


async def run(scenes_path: Path, out_dir: Path, voice: str, rate: str) -> None:
    data = json.loads(scenes_path.read_text(encoding="utf-8"))
    scenes = data.get("scenes", [])
    if not scenes:
        sys.exit(f"No scenes found in {scenes_path} - run prepare.py first.")
    out_dir.mkdir(parents=True, exist_ok=True)

    lines = []
    for scene in scenes:
        text = (scene.get("voiceover") or "").strip()
        if not text:
            continue
        lines.append(text)
        scene_id = int(scene.get("id", len(lines)))
        await synthesise(text, voice, rate, out_dir / f"scene_{scene_id:02d}.mp3")

    if not lines:
        sys.exit("Scenes JSON contains no voiceover lines.")
    # One combined track for Whisper captions and ffmpeg assembly.
    await synthesise(" ".join(lines), voice, rate, out_dir / "voiceover.mp3")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--scenes", default="scenes.json", help="Scenes JSON from prepare.py")
    parser.add_argument("--out-dir", default="audio", help="Folder for the MP3 files")
    parser.add_argument("--voice", default="en-GB-SoniaNeural", help="edge-tts voice name")
    parser.add_argument("--rate", default="+0%", help="Speaking rate, e.g. +10%% or -10%%")
    args = parser.parse_args()
    asyncio.run(run(Path(args.scenes), Path(args.out_dir), args.voice, args.rate))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
