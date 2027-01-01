# La Mazmorra — Batch Voice-Cloning TTS

Generates pre-rendered MP3 story voiceovers offline (starting with **Gandalf**), so `game/index.html` plays cloned audio instantaneously with **no runtime server** and automatically falls back to browser `window.speechSynthesis` if an MP3 is missing.

## 1. One-Time Local Setup

Recommended Python version: **3.10 or 3.11** (XTTS-v2 / `coqui-tts` installs most reliably there) plus `ffmpeg`.

```bash
# macOS
brew install ffmpeg python@3.11

# Ubuntu / Debian
sudo apt-get install ffmpeg python3.11 python3.11-venv

# Create venv & install dependencies
python3.11 -m venv tts/.venv
source tts/.venv/bin/activate
pip install -r tts/requirements.txt
```

## 2. Dry Run (No Model Required)

Inspect stripped story text, sentence chunks, hashes, and output paths:

```bash
python3 tts/generate_audio.py --voice gandalf --from-html game/index.html --dry-run
```

## 3. Generate Story Audio

```bash
source tts/.venv/bin/activate

# All 8 stories currently in game/index.html
python3 tts/generate_audio.py --voice gandalf --from-html game/index.html

# Only a specific day (e.g. newly added Day 9 in your daily automation)
python3 tts/generate_audio.py --voice gandalf --from-json build/ci_content.json --days 9

# Force regeneration even if cached hash matches
python3 tts/generate_audio.py --voice gandalf --from-html game/index.html --force
```

Outputs are saved to:
- `audio/stories/gandalf/day_01.mp3`, `day_02.mp3`, …
- `audio/stories/gandalf/manifest.json` (SHA-256 hashes, character counts, durations)

Already-generated unchanged days are skipped automatically on re-runs.

## 4. Daily Automation Flow

```bash
# Inside your daily job, after generating 20 new words + story into build/ci_content.json:
tts/.venv/bin/python tts/generate_audio.py --voice gandalf --from-json build/ci_content.json
python3 build/build_v2.py
```

`game/index.html` automatically looks for `../audio/stories/gandalf/day_XX.mp3` (zero-padded 2 digits) and falls back to `window.speechSynthesis` if missing.

## 5. Adding Future Characters

1. Place a clean 6–30s reference clip in `audio/` (e.g. `audio/golem_sample.mp3`).
2. Add an entry to `tts/voices.json`:
   ```json
   "golem": {
     "name": "Gólem de ecos",
     "language": "es",
     "source_mp3": "../audio/golem_sample.mp3",
     "reference_audio": "../audio/voices/golem.wav",
     "output_dir": "../audio/lines/golem",
     "speed": 0.95,
     "sentence_pause_ms": 250,
     "description": "Echo Golem boss lines."
   }
   ```
3. Run:
   ```bash
   python3 tts/generate_audio.py --voice golem --text "Habla claro, viajero." --out audio/lines/golem/intro.mp3
   ```

## Notes
- XTTS-v2 downloads ~1.8–2 GB of weights on first run.
- Do not commit `tts/.venv/` or large model caches to Drive/git.
- XTTS-v2 uses the **CPML** license (non-commercial personal use is fine).
