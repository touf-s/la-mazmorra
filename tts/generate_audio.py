#!/usr/bin/env python3
"""Batch voice-cloning TTS generator for La Mazmorra.

Generates cached per-day story audio (starting with Gandalf, extensible to
other characters via voices.json) so the game plays pre-rendered MP3s with
zero runtime server dependency and falls back to browser speechSynthesis when
an audio file is missing.

Examples:
    # Inspect sentence chunks & hashes without installing XTTS-v2:
    python3 tts/generate_audio.py --voice gandalf --from-html game/index.html --dry-run

    # Generate all 8 stories from game/index.html:
    python3 tts/generate_audio.py --voice gandalf --from-html game/index.html

    # Generate from build/ci_content.json (daily automation pipeline):
    python3 tts/generate_audio.py --voice gandalf --from-json build/ci_content.json

    # Generate a single line/story for any registered character:
    python3 tts/generate_audio.py --voice gandalf --text "Hola, viajero." --out audio/lines/gandalf_hi.mp3
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path
from typing import List

SCRIPT_DIR = Path(__file__).resolve().parent
VOICES_PATH = SCRIPT_DIR / "voices.json"
DEFAULT_MODEL = "tts_models/multilingual/multi-dataset/xtts_v2"
MAX_CHUNK_CHARS = 220
TAG_RE = re.compile(r"\[\[[^|\]]*\|([^\]]*)\]\]")
DAY_STORIES_RE = re.compile(r"DAY_STORIES=(\[.*?\]);", re.S)


def load_voices() -> dict:
    with VOICES_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


def resolve_voice(voices: dict, voice_id: str) -> dict:
    if voice_id not in voices:
        available = ", ".join(sorted(voices.keys()))
        raise SystemExit(f"Unknown voice '{voice_id}'. Available: {available}")
    cfg = dict(voices[voice_id])
    for key in ("source_mp3", "reference_audio", "output_dir"):
        if key in cfg and cfg[key]:
            cfg[key] = str((SCRIPT_DIR / cfg[key]).resolve())
    return cfg


def strip_story_tags(text: str) -> str:
    """Replace inline clickable tags like [[el plazo|el plazo]] with display text."""
    cleaned = TAG_RE.sub(r"\1", text)
    return re.sub(r"\s+", " ", cleaned).strip()


def split_sentences(text: str, max_chars: int = MAX_CHUNK_CHARS) -> List[str]:
    """Split text into sentence-sized chunks suitable for XTTS-v2 Spanish synthesis."""
    raw_parts = re.split(r"(?<=[.!?])\s+", text.strip())
    chunks: List[str] = []
    for part in raw_parts:
        part = part.strip()
        if not part:
            continue
        if len(part) <= max_chars:
            if chunks and len(chunks[-1]) + 1 + len(part) <= max_chars:
                chunks[-1] = f"{chunks[-1]} {part}"
            else:
                chunks.append(part)
            continue
        # Fall back to clause splitting on very long sentences.
        sub_parts = re.split(r"(?<=[,;:])\s+", part)
        buf = ""
        for sp in sub_parts:
            sp = sp.strip()
            if not sp:
                continue
            if not buf:
                buf = sp
            elif len(buf) + 1 + len(sp) <= max_chars:
                buf = f"{buf} {sp}"
            else:
                chunks.append(buf)
                buf = sp
        if buf:
            # Hard-split only if a single clause still exceeds max_chars.
            while len(buf) > max_chars:
                cut = buf.rfind(" ", 0, max_chars)
                if cut <= 0:
                    cut = max_chars
                chunks.append(buf[:cut].strip())
                buf = buf[cut:].strip()
            if buf:
                chunks.append(buf)
    return chunks


def extract_stories_from_html(html_path: Path) -> List[str]:
    html = html_path.read_text(encoding="utf-8")
    m = DAY_STORIES_RE.search(html)
    if not m:
        raise SystemExit(f"Could not find DAY_STORIES=[...] in {html_path}")
    stories = json.loads(m.group(1))
    if not isinstance(stories, list) or not all(isinstance(s, str) for s in stories):
        raise SystemExit("DAY_STORIES is not a JSON list of strings.")
    return stories


def extract_stories_from_json(json_path: Path) -> List[str]:
    data = json.loads(json_path.read_text(encoding="utf-8"))
    stories = data.get("stories")
    if not isinstance(stories, list) or not all(isinstance(s, str) for s in stories):
        raise SystemExit(f"Expected a 'stories' list of strings in {json_path}")
    return stories


def file_sha256(path: Path) -> str:
    if not path.exists():
        return ""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


def content_hash(model: str, voice_id: str, language: str, plain_text: str, ref_hash: str = "") -> str:
    payload = json.dumps(
        {
            "model": model,
            "voice": voice_id,
            "language": language,
            "ref_hash": ref_hash,
            "text": plain_text,
        },
        ensure_ascii=False,
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def ensure_ffmpeg() -> str | None:
    return shutil.which("ffmpeg")


def prepare_reference_wav(cfg: dict) -> Path:
    ref_wav = Path(cfg["reference_audio"])
    if ref_wav.exists() and ref_wav.stat().st_size > 0:
        return ref_wav
    src = Path(cfg.get("source_mp3", ""))
    if not src.exists():
        raise SystemExit(
            f"Reference audio not found: {ref_wav} (and source MP3 missing: {src})"
        )
    ffmpeg = ensure_ffmpeg()
    if not ffmpeg:
        raise SystemExit(
            "ffmpeg is required to convert reference MP3 to mono 24kHz WAV. "
            "Install ffmpeg or provide a WAV at: " + str(ref_wav)
        )
    ref_wav.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        ffmpeg, "-y", "-i", str(src),
        "-ac", "1", "-ar", "24000",
        "-af", "silenceremove=start_periods=1:start_threshold=-45dB",
        str(ref_wav),
    ]
    subprocess.run(cmd, check=True)
    return ref_wav


def concat_wavs(wav_paths: List[Path], out_wav: Path, pause_ms: int = 300) -> float:
    """Concatenate mono WAV files with silence padding. Returns duration in seconds."""
    if not wav_paths:
        raise ValueError("No WAV chunks to concatenate.")
    with wave.open(str(wav_paths[0]), "rb") as w0:
        params = w0.getparams()
    silence_frames = int(params.framerate * (pause_ms / 1000.0))
    silence_bytes = b"\x00" * (silence_frames * params.nchannels * params.sampwidth)

    total_frames = 0
    with wave.open(str(out_wav), "wb") as out:
        out.setparams(params)
        for i, p in enumerate(wav_paths):
            with wave.open(str(p), "rb") as wi:
                if (wi.getnchannels(), wi.getsampwidth(), wi.getframerate()) != (
                    params.nchannels, params.sampwidth, params.framerate
                ):
                    raise ValueError(f"Mismatched WAV format in {p}")
                data = wi.readframes(wi.getnframes())
                out.writeframes(data)
                total_frames += wi.getnframes()
            if i < len(wav_paths) - 1 and silence_bytes:
                out.writeframes(silence_bytes)
                total_frames += silence_frames
    return total_frames / float(params.framerate)


def finalize_audio(src_wav: Path, out_path: Path) -> Path:
    """Encode normalized mono MP3 via ffmpeg, or fall back to WAV if unavailable."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg = ensure_ffmpeg()
    if out_path.suffix.lower() == ".mp3" and ffmpeg:
        tmp_path = out_path.with_suffix(".tmp.mp3")
        cmd = [
            ffmpeg, "-y", "-i", str(src_wav),
            "-ac", "1", "-ar", "24000",
            "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
            "-b:a", "96k",
            str(tmp_path),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        tmp_path.replace(out_path)
        return out_path
    # Fallback: write WAV directly
    if out_path.suffix.lower() == ".mp3" and not ffmpeg:
        print("Warning: ffmpeg not found; writing WAV instead of MP3.", file=sys.stderr)
        out_path = out_path.with_suffix(".wav")
    tmp_path = out_path.with_suffix(".tmp.wav")
    shutil.copy2(src_wav, tmp_path)
    tmp_path.replace(out_path)
    return out_path


def load_tts_model(model_name: str):
    try:
        import soundfile as sf
        import torch
        import torchaudio
        from TTS.api import TTS
    except ImportError as exc:
        raise SystemExit(
            "Missing TTS dependencies. Install with:\n"
            "  python3.11 -m venv tts/.venv && source tts/.venv/bin/activate\n"
            "  pip install -r tts/requirements.txt\n"
            f"Original error: {exc}"
        )

    # On CPU-only PyTorch 2.9+ environments, PyPI's torchcodec wheel can fail
    # looking for libnvrtc.so; fall back to soundfile for reading WAV clips.
    def _soundfile_load(path, *args, **kwargs):
        data, sr = sf.read(str(path), dtype="float32", always_2d=True)
        tensor = torch.from_numpy(data.T.copy())
        return tensor, sr

    _orig_load = torchaudio.load

    def _safe_load(path, *args, **kwargs):
        try:
            return _orig_load(path, *args, **kwargs)
        except Exception:
            return _soundfile_load(path, *args, **kwargs)

    torchaudio.load = _safe_load

    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"Loading model '{model_name}' on {device}...")
    tts = TTS(model_name).to(device)
    return tts


def synthesize_text(
    tts,
    text: str,
    ref_wav: Path,
    language: str,
    out_path: Path,
    pause_ms: int = 300,
) -> tuple[Path, float]:
    chunks = split_sentences(text)
    if not chunks:
        raise ValueError("Cannot synthesize empty text.")
    with tempfile.TemporaryDirectory(prefix="mazmorra_tts_") as td:
        tmp_dir = Path(td)
        wav_paths: List[Path] = []
        for idx, chunk in enumerate(chunks, 1):
            wav_p = tmp_dir / f"chunk_{idx:03d}.wav"
            tts.tts_to_file(
                text=chunk,
                speaker_wav=str(ref_wav),
                language=language,
                file_path=str(wav_p),
            )
            if not wav_p.exists() or wav_p.stat().st_size < 100:
                raise RuntimeError(f"Generated empty audio for chunk {idx}: {chunk!r}")
            wav_paths.append(wav_p)
        merged_wav = tmp_dir / "merged.wav"
        duration_s = concat_wavs(wav_paths, merged_wav, pause_ms=pause_ms)
        final_path = finalize_audio(merged_wav, out_path)
    return final_path, round(duration_s, 2)


def load_manifest(path: Path) -> dict:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {"version": 1, "items": {}}


def save_manifest(path: Path, manifest: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp.json")
    tmp.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Batch voice-cloning TTS generator for La Mazmorra.")
    p.add_argument("--voice", default="gandalf", help="Character ID from tts/voices.json")
    p.add_argument("--model", default=DEFAULT_MODEL, help="XTTS model identifier")
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--from-html", type=Path, help="Extract DAY_STORIES from game/index.html")
    src.add_argument("--from-json", type=Path, help="Read 'stories' list from ci_content.json")
    src.add_argument("--text", help="Single text string to synthesize")
    src.add_argument("--text-file", type=Path, help="Single text file to synthesize")
    p.add_argument("--out", type=Path, help="Output file path (for --text / --text-file)")
    p.add_argument("--days", help="Comma-separated 1-based day numbers to generate (e.g. 1,2,8)")
    p.add_argument("--force", action="store_true", help="Regenerate even if hash matches manifest")
    p.add_argument("--dry-run", action="store_true", help="Show plan & chunks without running TTS")
    return p.parse_args()


def main() -> int:
    args = parse_args()
    voices = load_voices()
    cfg = resolve_voice(voices, args.voice)
    language = cfg.get("language", "es")
    pause_ms = int(cfg.get("sentence_pause_ms", 300))
    out_dir = Path(cfg["output_dir"])
    manifest_path = out_dir / "manifest.json"
    manifest = load_manifest(manifest_path)

    jobs: List[tuple[str, str, Path]] = []
    if args.text is not None or args.text_file is not None:
        raw = args.text if args.text is not None else args.text_file.read_text(encoding="utf-8")
        plain = strip_story_tags(raw)
        if not plain:
            raise SystemExit("Input text is empty.")
        if not args.out:
            raise SystemExit("--out is required with --text or --text-file.")
        jobs.append(("single", plain, args.out.resolve()))
    else:
        stories = (
            extract_stories_from_html(args.from_html)
            if args.from_html
            else extract_stories_from_json(args.from_json)
        )
        selected = None
        if args.days:
            selected = {int(x.strip()) for x in args.days.split(",") if x.strip()}
        for idx, raw in enumerate(stories, 1):
            if selected is not None and idx not in selected:
                continue
            plain = strip_story_tags(raw)
            key = f"day_{idx:02d}"
            jobs.append((key, plain, out_dir / f"{key}.mp3"))

    if not jobs:
        print("No jobs selected.")
        return 0

    ref_src = Path(cfg.get("source_mp3") or cfg["reference_audio"])
    ref_hash = file_sha256(ref_src)

    if args.dry_run:
        print(f"DRY RUN — voice={args.voice} ({cfg['name']}), language={language}, model={args.model}, ref_hash={ref_hash}")
        print(f"Output dir: {out_dir}")
        for key, plain, out_path in jobs:
            h = content_hash(args.model, args.voice, language, plain, ref_hash=ref_hash)
            chunks = split_sentences(plain)
            cached = manifest["items"].get(key, {}).get("hash") == h and out_path.exists()
            status = "SKIP (cached)" if (cached and not args.force) else "GENERATE"
            print(f"\n[{key}] {status} | hash={h} | {len(plain)} chars | {len(chunks)} chunks -> {out_path.name}")
            for i, c in enumerate(chunks, 1):
                print(f"  {i}. ({len(c)}c) {c}")
        return 0

    ref_wav = prepare_reference_wav(cfg)
    tts = None
    generated = 0
    skipped = 0

    for key, plain, out_path in jobs:
        h = content_hash(args.model, args.voice, language, plain, ref_hash=ref_hash)
        entry = manifest["items"].get(key)
        if not args.force and entry and entry.get("hash") == h and out_path.exists():
            print(f"[{key}] Skipped (up-to-date): {out_path}")
            skipped += 1
            continue
        if tts is None:
            tts = load_tts_model(args.model)
        print(f"[{key}] Synthesizing {len(plain)} chars with '{args.voice}' -> {out_path}...")
        final_path, duration_s = synthesize_text(
            tts, plain, ref_wav, language, out_path, pause_ms=pause_ms
        )
        manifest["items"][key] = {
            "file": final_path.name,
            "voice": args.voice,
            "language": language,
            "model": args.model,
            "hash": h,
            "chars": len(plain),
            "duration_s": duration_s,
        }
        save_manifest(manifest_path, manifest)
        print(f"[{key}] Saved {final_path} ({duration_s}s)")
        generated += 1

    print(f"\nDone. Generated: {generated}, Skipped: {skipped}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
