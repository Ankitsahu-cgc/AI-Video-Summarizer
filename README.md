# AI Video Summarizer

Local-first study notes from lectures, recordings and transcripts. Built for students and developers who want a useful revision aid without paying for an API or uploading private notes to a third-party service.

![License: MIT](https://img.shields.io/badge/license-MIT-green)
[![CI](https://github.com/Ankitsahu-cgc/AI-Video-Summarizer/actions/workflows/ci.yml/badge.svg)](https://github.com/Ankitsahu-cgc/AI-Video-Summarizer/actions/workflows/ci.yml)

## What it does

- Paste text and generate chronological extractive study notes and source-grounded fill-in-the-blank quizzes.
- Transcribe local audio or video using CPU-friendly Faster Whisper (optional; tiny, base and small models).
- Process the entire accepted recording rather than silently removing later sections. Explicit maximums: 100 MB and 60 minutes of media; 250,000 transcript characters.
- Get timestamped transcripts, five-minute chapter highlights, review questions and answer keys.
- Export Markdown, JSON and SRT (when timestamps exist); print study notes or save as PDF using the browser.
- Use the responsive local web interface, CLI or documented FastAPI endpoints.

The summary engine selects representative source sentences, not newly generated factual claims. It does **not** translate, guarantee accuracy, or produce a multiple-choice quiz. Speech recognition may be inaccurate; review results against the source. Short or unpunctuated transcripts and languages without whitespace-separated words may yield fewer quiz questions. This repository is intended for local single-user experimentation, not a public upload service.

## Try without downloading AI models

Requires Python 3.10–3.12 recommended and a recent browser. The text-only workflow does not need FFmpeg, Torch, a GPU, an API key, or a model download.

```bash
git clone https://github.com/Ankitsahu-cgc/AI-Video-Summarizer.git
cd AI-Video-Summarizer
python -m venv .venv
# macOS/Linux
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .
python app.py
```

Open **http://127.0.0.1:8000** and select **Try an example** or paste your transcript. Interactive API docs: **http://127.0.0.1:8000/docs**.

## Add media transcription

Install FFmpeg and ensure both `ffmpeg` and `ffprobe` are on PATH.

- Ubuntu/Debian: `sudo apt install ffmpeg`
- macOS (Homebrew): `brew install ffmpeg`
- Windows: get a build linked from [ffmpeg.org/download.html](https://ffmpeg.org/download.html), extract it, and add its bin directory to PATH.

```bash
python -m pip install -e ".[media]"
python app.py
```

Select **Audio / video**, choose an authorized recording and start processing. The first run downloads model weights and needs internet access and disk space. After downloading, processing uses the local CPU; model caches may still check for updates. Start with **tiny** on a modest laptop. Long recordings or larger models can be slow. Use **base** or **small** when you can trade speed and RAM for potentially better recognition.

Video codecs, noise and language support vary; no speech may produce an actionable error rather than fabricated notes. Supported file suffixes: MP4, M4V, MOV, WebM, MKV, MP3, WAV, M4A, FLAC, OGG, AAC, Opus.

## CLI

After installing the package:

```bash
vidsum --text examples/lecture.txt --format markdown --output study-notes.md
vidsum --media lecture.mp4 --model tiny --format srt --output lecture.srt
vidsum --media lecture.wav --language hi --points 8 --quiz-count 4 --format json
```

The CLI refuses to overwrite existing output files. Omit `--output` to print to stdout. Plain transcripts have no timestamps; SRT requires media recognition.

Optional single-video YouTube input is **CLI-only**. Only download recordings that you own or have explicit permission to download, consistent with the platform's rules. No playlists, live streams or arbitrary remote URLs are supported; availability may change.

```bash
python -m pip install -e ".[youtube,media]"
vidsum --youtube "https://www.youtube.com/watch?v=VIDEO_ID" --authorized-download --format markdown
```

Replace VIDEO_ID with the actual 11-character identifier for your authorized video. If remote loading fails, use a local recording. Do not expose the CLI download capability as a hosted endpoint.

## API

The server binds to localhost by default. Try an example without transcription:

```bash
curl -X POST http://127.0.0.1:8000/api/summarize \
  -H "Content-Type: application/json" \
  -d '{"transcript":"Machine learning learns patterns from data. Regression predicts a continuous value. A test set measures generalization.","points":4,"quiz_count":2}'
```

| Endpoint | Input | Output |
| --- | --- | --- |
| GET /api/health | none | version and limits |
| POST /api/summarize | JSON transcript, points (1–20), quiz_count (0–10) | structured study notes |
| POST /api/transcribe | multipart file, model, optional language, points, quiz_count | study notes with timestamps |

Use the [API guide](docs/API.md) for schemas, examples, and error semantics.

## Docker (optional)

```bash
docker build -t video-notes .
docker run --rm -p 127.0.0.1:8000:8000 -v videosummarizer-models:/home/app/.cache video-notes
```

The container installs FFmpeg and transcription dependencies. The first inference still downloads a model. Keep the port restricted to localhost, as shown. Docker is optional and not required for a lightweight laptop.

## Architecture

```mermaid
flowchart LR
 A[Transcript] --> D[Extractive study notes]
 B[Local recording] --> C[FFmpeg + Faster Whisper] --> D
 D --> E[Summary and review quiz]
 C --> F[Timestamped segments and chapters]
 E --> G[CLI / API / browser]
 F --> G
```

- `videosummarizer/core.py`: text segmentation, frequency-based scoring, chronological coverage, chapter notes, cloze quizzes and exports.
- `videosummarizer/media.py`: bounded media decoding and lazy local recognition; optional authorized CLI download.
- `videosummarizer/api.py`: validated FastAPI routes and temporary upload handling.
- `videosummarizer/static/`: browser workspace served by FastAPI.
- `videosummarizer/cli.py`: scriptable command-line interface.
- `tests/`: standard-library unit tests and API integration tests.

## Development and contribution

```bash
python -m pip install -e ".[dev]"
python -m unittest discover -s tests -v
```

FFmpeg integration tests skip when FFmpeg is unavailable. Speech recognition and download tests substitute local test doubles so default CI does not download models or videos. For a real-media smoke test, install the media extra and follow the [manual test guide](docs/TESTING.md).

- [Contributing](CONTRIBUTING.md)
- [Roadmap](docs/ROADMAP.md)
- [Security & privacy](SECURITY.md)
- [Changelog](CHANGELOG.md)

Feedback from students and other developers is welcome: report reproducible defects, propose improvements and share opt-in experience through GitHub issues. Avoid sharing private lecture transcripts or media. Documentation and accessibility contributions are welcome too.

## License

MIT; see [LICENSE](LICENSE). Third-party dependencies, media and model weights retain their respective licenses. The optional AI models are not bundled in this repository. Only process content you are authorized to use.
