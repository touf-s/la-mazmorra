# La Mazmorra

A Spanish learning dungeon crawler with daily stories, 20 new words per day, and automated **XTTS-v2** voice-cloned narration (starting with **Gandalf**).

## Layout

- `game/index.html` — Single-file playable game (wired to `../audio/stories/gandalf/day_XX.mp3` with automatic fallback to browser `window.speechSynthesis`).
- `game/words.csv` — Daily vocabulary (UTF-8 with BOM).
- `audio/gandalf_sample.mp3` — Reference voice clip for cloning Gandalf.
- `audio/stories/gandalf/` — Generated daily MP3s (`day_01.mp3`, …) and `manifest.json` (SHA-256 cache metadata).
- `tts/` — Batch voice-cloning pipeline (`voices.json`, `generate_audio.py`, `patch_game.py`, `requirements.txt`, `README.md`).
- `.github/workflows/daily-tts.yml` — Automated GitHub Actions workflow that generates new story MP3s on push (or manually).

## Daily Automated Pipeline

1. Your orchestrator chat commits the new day's story (either in `build/ci_content.json` or `game/index.html`).
2. **GitHub Actions** (`Daily Gandalf TTS`) runs automatically:
   - Restores cached XTTS-v2 model weights.
   - Runs `tts/generate_audio.py --voice gandalf` (skips unchanged cached days via SHA-256 hashes in `manifest.json`).
   - Commits the new `audio/stories/gandalf/day_XX.mp3` and updated `manifest.json`.
3. Opening the game plays the new story in Gandalf's cloned voice automatically (or falls back to browser speech if the MP3 isn't ready yet).

## Local Usage

See [`tts/README.md`](tts/README.md) for local Python setup, `--dry-run`, and how to add voices for additional characters in `tts/voices.json`.
