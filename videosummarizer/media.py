"""Media helpers. Model downloads are lazy; media is processed locally."""
from __future__ import annotations

from functools import lru_cache
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import threading
from urllib.parse import urlsplit, parse_qs

from .core import MAX_TEXT_CHARS, Segment, make_result

MAX_BYTES = 100 * 1024 * 1024
MAX_SECONDS = 3600
EXTENSIONS = {".mp4", ".m4v", ".mov", ".webm", ".mkv", ".mp3", ".wav", ".m4a", ".flac", ".ogg", ".aac", ".opus"}
MODELS = ("tiny", "base", "small")
_LOCK = threading.Lock()


class MediaError(ValueError):
    """An actionable media processing failure."""


def check_source(path: Path) -> None:
    if not path.is_file():
        raise MediaError("Media file not found.")
    if path.suffix.lower() not in EXTENSIONS:
        raise MediaError("Unsupported audio or video format.")
    if not 0 < path.stat().st_size <= MAX_BYTES:
        raise MediaError("Media must be non-empty and no larger than 100 MB.")


def _run(args: list[str], timeout: int) -> str:
    try:
        return subprocess.run(args, check=True, capture_output=True, text=True, timeout=timeout).stdout
    except FileNotFoundError as exc:
        raise MediaError("Install FFmpeg and ensure ffmpeg and ffprobe are on PATH.") from exc
    except subprocess.TimeoutExpired as exc:
        raise MediaError("Media processing timed out.") from exc
    except subprocess.CalledProcessError as exc:
        raise MediaError("Unable to decode media; check that it is a valid file with audio.") from exc


def extract_audio(source: Path, output: Path) -> float:
    check_source(source)
    info = json.loads(_run(["ffprobe", "-v", "error", "-protocol_whitelist", "file,pipe",
                            "-show_entries", "format=duration:stream=codec_type", "-of", "json", str(source.resolve())], 30))
    if not any(s.get("codec_type") == "audio" for s in info.get("streams", [])):
        raise MediaError("The media has no audio stream.")
    try:
        duration = float(info["format"]["duration"])
    except (KeyError, ValueError, TypeError) as exc:
        raise MediaError("Could not determine media duration.") from exc
    if not math.isfinite(duration) or not 0 < duration <= MAX_SECONDS:
        raise MediaError("Media duration must be greater than zero and at most 60 minutes; split longer recordings.")
    output.parent.mkdir(parents=True, exist_ok=True)
    # Decode the whole file, with a safety bound for malformed duration metadata.
    _run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-protocol_whitelist", "file,pipe",
          "-i", str(source.resolve()), "-map", "0:a:0", "-vn", "-ar", "16000", "-ac", "1",
          "-c:a", "pcm_s16le", "-t", str(MAX_SECONDS + 1), str(output.resolve())], 300)
    if not output.is_file() or output.stat().st_size <= 44:
        raise MediaError("Decoded audio is empty.")
    if output.stat().st_size > (MAX_SECONDS + 0.5) * 32000 + 4096:
        raise MediaError("Decoded audio exceeds 60 minutes; split the recording.")
    return duration


@lru_cache(maxsize=1)
def _model(name: str):
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise MediaError("Install transcription support: pip install -e '.[media]'") from exc
    try:
        return WhisperModel(name, device="cpu", compute_type="int8", cpu_threads=4, num_workers=1)
    except Exception as exc:
        raise MediaError("Unable to load the Whisper model. Check the model cache and internet connection.") from exc


def transcribe(source: Path, workspace: Path, *, model: str = "tiny", language: str | None = None,
               points: int = 6, quiz_count: int = 4) -> dict:
    if model not in MODELS:
        raise MediaError("Select tiny, base, or small.")
    if language and not re.fullmatch(r"[a-z]{2,3}", language):
        raise MediaError("Language must be a two- or three-letter code, or automatic.")
    audio = workspace / "audio.wav"
    extract_audio(source, audio)
    segments = []
    chars = 0
    try:
        # Single inference at a time to avoid exhausting a modest CPU laptop.
        with _LOCK:
            generated, info = _model(model).transcribe(str(audio), language=language or None, beam_size=3, vad_filter=True)
            for s in generated:
                value = s.text.strip()
                if value:
                    chars += len(value) + 1
                    if chars > MAX_TEXT_CHARS:
                        raise MediaError("Transcript is too large; split the recording.")
                    segments.append(Segment(float(s.start), float(s.end), value))
    except MediaError:
        raise
    except Exception as exc:
        raise MediaError("Transcription failed. Try a smaller model or check the audio and language.") from exc
    return make_result(" ".join(s.text for s in segments), segments=segments, language=info.language,
                       points=points, quiz_count=quiz_count)


def normalize_youtube(url: str) -> str:
    """Allow only a single ordinary YouTube video; no arbitrary host/playlist."""
    try:
        u = urlsplit(url.strip())
        if u.scheme != "https" or u.username or u.password or u.port not in (None, 443):
            raise ValueError
        if u.hostname in {"youtube.com", "www.youtube.com", "m.youtube.com"} and u.path == "/watch":
            ident = parse_qs(u.query).get("v", [""])[0]
        elif u.hostname == "youtu.be":
            ident = u.path.strip("/")
        else:
            raise ValueError
        if not re.fullmatch(r"[A-Za-z0-9_-]{11}", ident):
            raise ValueError
        return "https://www.youtube.com/watch?v=" + ident
    except ValueError as exc:
        raise MediaError("Provide a valid HTTPS YouTube watch or youtu.be video URL.") from exc


def download_youtube(url: str, workspace: Path) -> Path:
    """CLI-only opt-in for videos the user is authorized to download."""
    url = normalize_youtube(url)
    executable = shutil.which("yt-dlp")
    if not executable:
        raise MediaError("Install optional YouTube support: pip install -e '.[youtube]'")
    _run([executable, "--ignore-config", "--no-playlist", "--no-cache-dir", "--no-progress",
          "--socket-timeout", "20", "--retries", "1", "--fragment-retries", "1",
          "--max-filesize", "100M", "--match-filter", "duration <= 3600 & !is_live",
          "-f", "bestaudio[ext=m4a]/bestaudio", "-o", str(workspace / "source.%(ext)s"),
          "--", url], 300)
    found = [p for p in workspace.glob("source.*") if p.suffix.lower() in EXTENSIONS]
    if len(found) != 1:
        raise MediaError("Download did not produce a supported file. Use an authorized upload instead.")
    check_source(found[0])
    return found[0]
