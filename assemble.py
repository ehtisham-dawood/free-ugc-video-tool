#!/usr/bin/env python3
"""Assemble the final UGC video with ffmpeg (free, local).

    python assemble.py --scenes scenes.json --clips-dir clips \
        --audio audio/voiceover.mp3 --captions captions/voiceover.srt \
        --out output/video.mp4

Steps:
  1. Takes the Wan2.2 scene clips (clips/scene_01.mp4, scene_02.mp4, ...)
     in scenes-JSON order.
  2. Normalises every clip to 1080x1920 (9:16) at 30 fps and concatenates.
  3. Lays the edge-tts voiceover (see voiceover.py) over the video.
  4. Burns in Whisper captions when an .srt file is given. Pass
     --make-captions to generate them first with the local Whisper CLI
     (pip install openai-whisper).

Requires ffmpeg on your PATH: https://ffmpeg.org/download.html
"""

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path


def run(command: list) -> None:
    print("+", " ".join(str(part) for part in command))
    subprocess.run(command, check=True)


def find_clips(scenes_path: Path, clips_dir: Path) -> list:
    scenes = json.loads(scenes_path.read_text(encoding="utf-8")).get("scenes", [])
    clips = []
    for scene in scenes:
        scene_id = int(scene.get("id", len(clips) + 1))
        clip = clips_dir / f"scene_{scene_id:02d}.mp4"
        if not clip.exists():
            sys.exit(f"Missing Wan2.2 clip: {clip} (generate it from the scene prompt first)")
        clips.append(clip)
    if not clips:
        sys.exit(f"No scenes found in {scenes_path} - run prepare.py first.")
    return clips


def make_captions(audio: Path, captions_dir: Path, model: str) -> Path:
    if shutil.which("whisper") is None:
        sys.exit("Whisper CLI not found. Run: pip install openai-whisper")
    captions_dir.mkdir(parents=True, exist_ok=True)
    run(["whisper", str(audio), "--model", model,
         "--output_format", "srt", "--output_dir", str(captions_dir)])
    return captions_dir / (audio.stem + ".srt")


def escape_subtitle_path(path: Path) -> str:
    text = str(path.resolve()).replace("\\", "/")
    return text.replace(":", "\\:").replace("'", "\\'")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--scenes", default="scenes.json", help="Scenes JSON from prepare.py")
    parser.add_argument("--clips-dir", default="clips", help="Folder with Wan2.2 scene_XX.mp4 clips")
    parser.add_argument("--audio", default="audio/voiceover.mp3", help="Voiceover MP3 from voiceover.py")
    parser.add_argument("--captions", default="", help="Whisper .srt caption file to burn in (optional)")
    parser.add_argument("--make-captions", action="store_true",
                        help="Generate captions with local Whisper before assembling")
    parser.add_argument("--whisper-model", default="base", help="Whisper model for --make-captions")
    parser.add_argument("--out", default="output/video.mp4", help="Final MP4 path")
    args = parser.parse_args()

    if shutil.which("ffmpeg") is None:
        sys.exit("ffmpeg not found on PATH. Install it from https://ffmpeg.org/download.html")
    audio = Path(args.audio)
    if not audio.exists():
        sys.exit(f"Voiceover not found: {audio} (run voiceover.py first)")

    clips = find_clips(Path(args.scenes), Path(args.clips_dir))
    captions = Path(args.captions) if args.captions else None
    if args.make_captions:
        captions = make_captions(audio, Path("captions"), args.whisper_model)
    if captions is not None and not captions.exists():
        sys.exit(f"Caption file not found: {captions}")

    # Normalise each clip to 1080x1920/30fps, then concat in scene order.
    filters = []
    for index in range(len(clips)):
        filters.append(
            f"[{index}:v]scale=1080:1920:force_original_aspect_ratio=increase,"
            f"crop=1080:1920,fps=30,setsar=1[v{index}]"
        )
    concat_inputs = "".join(f"[v{index}]" for index in range(len(clips)))
    filters.append(f"{concat_inputs}concat=n={len(clips)}:v=1:a=0[joined]")
    if captions is not None:
        style = "FontSize=18,Bold=1,PrimaryColour=&HFFFFFF&,OutlineColour=&H000000&,BorderStyle=1,Outline=2,Alignment=2,MarginV=60"
        filters.append(f"[joined]subtitles='{escape_subtitle_path(captions)}':force_style='{style}'[vout]")
        video_label = "[vout]"
    else:
        video_label = "[joined]"

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    command = ["ffmpeg", "-y"]
    for clip in clips:
        command += ["-i", str(clip)]
    command += [
        "-i", str(audio),
        "-filter_complex", ";".join(filters),
        "-map", video_label,
        "-map", f"{len(clips)}:a",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest", "-movflags", "+faststart",
        str(out),
    ]
    run(command)
    print(f"Done: {out} ({len(clips)} scenes, 1080x1920)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
