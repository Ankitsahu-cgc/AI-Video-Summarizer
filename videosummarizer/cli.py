"""Command-line notes and exports."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from .core import make_result, to_markdown, to_srt
from .media import MODELS, download_youtube, transcribe


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="vidsum", description="Create local study notes from a transcript or media.")
    modes = p.add_mutually_exclusive_group(required=True)
    modes.add_argument("--text", type=Path, help="UTF-8 transcript file")
    modes.add_argument("--media", type=Path, help="local media file")
    modes.add_argument("--youtube", help="authorized single YouTube video URL")
    p.add_argument("--authorized-download", action="store_true", help="confirm that you have permission to download the video")
    p.add_argument("--model", choices=MODELS, default="tiny")
    p.add_argument("--language", default=None, help="Whisper language code; automatic by default")
    p.add_argument("--points", type=int, default=6)
    p.add_argument("--quiz-count", type=int, default=4)
    p.add_argument("--format", choices=["json", "markdown", "srt"], default="markdown")
    p.add_argument("--output", type=Path, help="write output to this new file; defaults to stdout")
    args = p.parse_args(argv)
    if not 1 <= args.points <= 20 or not 0 <= args.quiz_count <= 10:
        p.error("points must be 1–20 and quiz count 0–10")
    if args.youtube and not args.authorized_download:
        p.error("--youtube requires --authorized-download")
    if args.text and args.format == "srt":
        p.error("plain text has no timestamp information")
    try:
        if args.text:
            if args.text.stat().st_size > 1_000_000:
                raise ValueError("Transcript file is too large; split it.")
            result = make_result(args.text.read_text(encoding="utf-8"), points=args.points, quiz_count=args.quiz_count)
        else:
            with TemporaryDirectory(prefix="vidsum-") as tmp:
                workspace = Path(tmp)
                path = download_youtube(args.youtube, workspace) if args.youtube else args.media
                result = transcribe(path, workspace, model=args.model, language=args.language,
                                    points=args.points, quiz_count=args.quiz_count)
        output = json.dumps(result, ensure_ascii=False, indent=2) if args.format == "json" else (
            to_srt(result) if args.format == "srt" else to_markdown(result))
        if args.output:
            with args.output.open("x", encoding="utf-8") as f:
                f.write(output)
        else:
            print(output)
        return 0
    except (ValueError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
