# Testing

## Fast automated checks

```bash
python -m pip install -e ".[dev]"
python -m unittest discover -s tests -v
```

The automated suite covers text ranking and chronology, deterministic source-derived quizzes, bounds, timestamps and exports, MIME/size validation, temporary-file cleanup, mock ASR processing, cross-origin checks, CLI behavior, and FFmpeg decoding where FFmpeg is installed. It does not download neural models or YouTube videos.

## Manual checks with real media

1. Install FFmpeg and `python -m pip install -e ".[media]"`.
2. Record an authorized spoken clip longer than 90 seconds, mentioning a distinct key phrase near the end.
3. Run `python app.py`, choose tiny, and upload the clip.
4. Verify the timestamped transcript covers speech after 90 seconds and compare the actual words with your recording.
5. Download SRT, Markdown and JSON; inspect the final segment. Print study notes to PDF.
6. Try a noise-only recording (error expected), malformed file, unsupported extension, and empty transcript.
7. For an authorized video, optionally try the CLI download with the youtube extra; platform errors are possible.

Measure CPU runtime and memory locally before choosing a larger model. Speech recognition accuracy and download compatibility depend on hardware, network and language. Do not claim benchmarks from a mock test.
