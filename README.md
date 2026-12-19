# free-ugc-video-tool

A **100% free** UGC (user-generated content) style product video generator. No paid APIs, no subscriptions, no per-video credits. Everything runs on open-source models and free tools you control.

## Pipeline

| Stage | Tool | Cost |
| --- | --- | --- |
| Scenes / script | `prepare.py` (templates from product, pain point, benefit) | Free |
| Image-to-video | [Wan2.2](https://github.com/Wan-Video/Wan2.2) open-source image-to-video (I2V) | Free |
| Voiceover | [edge-tts](https://github.com/rany2/edge-tts) (`voiceover.py`) | Free |
| Captions | [OpenAI Whisper](https://github.com/openai/whisper) (open-source, run locally) | Free |
| Assembly | [ffmpeg](https://ffmpeg.org/) (`assemble.py`) — concat, voiceover mix, burned-in captions, 1080x1920 export | Free |

Input: a product photo + three lines (product, pain, benefit). Output: a vertical 9:16 UGC-style ad video ready for TikTok, Reels and Shorts.

## How it works

1. **`prepare.py`** turns product / pain / benefit into a scenes JSON file: hook, problem, demo, benefit and call to action. Each scene has a Wan2.2 visual prompt, a voiceover line and a duration.
2. **Wan2.2 image-to-video** animates your product image once per scene, using each scene's visual prompt (run it in ComfyUI, or with the Wan2.2 repo directly). Save the clips as `clips/scene_01.mp4`, `clips/scene_02.mp4`, and so on.
3. **`voiceover.py`** reads the scenes JSON and generates one MP3 per scene with edge-tts, plus a combined `voiceover.mp3`.
4. **Whisper** transcribes the voiceover locally to an `.srt` caption file with accurate timings.
5. **`assemble.py`** uses ffmpeg to join the clips, lay the voiceover over them, burn in the captions and export a 1080x1920 MP4.

## GPU / Colab requirements

Wan2.2 is the only stage that needs a GPU. Everything else (edge-tts, Whisper `tiny`/`base`, ffmpeg) runs happily on CPU.

- **Recommended local GPU:** NVIDIA GPU with **16 GB+ VRAM** for Wan2.2 I2V at 720p (for example RTX 4060 Ti 16 GB, RTX 4070 Ti Super, RTX 3090/4090). Use the smaller Wan2.2 TI2V-5B model or quantised (GGUF/FP8) weights in ComfyUI if you have less VRAM.
- **Minimum local GPU:** 8–12 GB VRAM with quantised weights, lower resolution (480p) and fewer frames — slower, but workable.
- **No GPU? Use Google Colab:** the free Colab tier (T4, 16 GB VRAM) can run Wan2.2 TI2V-5B / quantised I2V workflows in ComfyUI. Free Colab sessions are time-limited and availability varies, so generate scene clips in batches and download them as you go. Colab Pro / Pro+ gives longer sessions and better GPUs if you want more throughput.
- **Disk:** allow roughly 20–40 GB for Wan2.2 weights, ComfyUI and generated clips.
- **Software:** Python 3.10+, ffmpeg on your PATH, and the packages below.

```bash
pip install edge-tts openai-whisper
# ffmpeg: https://ffmpeg.org/download.html  (or: sudo apt install ffmpeg / brew install ffmpeg)
```

## Quick start (one product)

```bash
# 1. Generate scenes JSON from product / pain / benefit
python prepare.py --product "GlowSerum vitamin C serum" \
  --pain "dull, tired-looking skin" \
  --benefit "visibly brighter skin in 14 days" \
  --image images/glowserum.jpg --out scenes.json

# 2. Generate the Wan2.2 clips for each scene prompt in scenes.json
#    (ComfyUI or the Wan2.2 repo) and save them as clips/scene_01.mp4 ... scene_05.mp4

# 3. Generate the voiceover with edge-tts
python voiceover.py --scenes scenes.json --out-dir audio --voice en-GB-SoniaNeural

# 4. Generate captions with Whisper (local, free)
whisper audio/voiceover.mp3 --model base --output_format srt --output_dir captions

# 5. Assemble the final vertical video with ffmpeg
python assemble.py --scenes scenes.json --clips-dir clips \
  --audio audio/voiceover.mp3 --captions captions/voiceover.srt \
  --out output/glowserum.mp4
```

## Batch mode: 100 products from CSV

Create `products.csv` with one row per product (100 rows is fine — the scripts loop row by row):

```csv
product,pain,benefit,image
GlowSerum vitamin C serum,"dull, tired-looking skin",visibly brighter skin in 14 days,images/glowserum.jpg
TrailBlaze insulated bottle,water that goes warm by midday,ice-cold drinks for 24 hours,images/bottle.jpg
```

Then generate a scenes JSON for every product in one go:

```bash
python prepare.py --csv products.csv --out-dir batch
# -> batch/001-glowserum-vitamin-c-serum/scenes.json, batch/002-.../scenes.json, ...
```

For each folder in `batch/`, run the same three steps: generate its Wan2.2 clips into `clips/`, run `voiceover.py --scenes <folder>/scenes.json --out-dir <folder>/audio`, transcribe with Whisper, then `assemble.py` to `<folder>/output.mp4`. A short shell loop does all 100:

```bash
for dir in batch/*/; do
  python voiceover.py --scenes "$dir/scenes.json" --out-dir "$dir/audio"
  whisper "$dir/audio/voiceover.mp3" --model base --output_format srt --output_dir "$dir/captions"
  python assemble.py --scenes "$dir/scenes.json" --clips-dir "$dir/clips" \
    --audio "$dir/audio/voiceover.mp3" --captions "$dir/captions/voiceover.srt" \
    --out "$dir/output.mp4"
done
```

The Wan2.2 clip generation is the slow part: on a free Colab T4, budget a few minutes per scene clip, so 100 products (500 clips) is an overnight / multi-session job. Queue products, download clips as they finish, and let the CPU stages (voiceover, captions, assembly) run locally in the loop above.

## Files

- `prepare.py` — product / pain / benefit (or a CSV of up to 100+ products) to scenes JSON with Wan2.2 prompts and voiceover lines.
- `voiceover.py` — scenes JSON to per-scene MP3s and a combined voiceover, using edge-tts.
- `assemble.py` — ffmpeg assembly: concat clips, mix voiceover, burn in Whisper captions, export 1080x1920.

## Notes

- edge-tts uses Microsoft Edge's online voices, so voiceover generation needs an internet connection (it is still free and needs no API key).
- Whisper and Wan2.2 run fully locally / on Colab, so your product images and audio stay under your control.
- Check the licences of Wan2.2, Whisper and the voices you use before commercial use, and make sure your product claims are accurate.
