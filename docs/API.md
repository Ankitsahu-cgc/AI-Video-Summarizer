# Local API

Start the application with `python app.py`. Base URL: http://127.0.0.1:8000. Visit /docs for interactive OpenAPI details.

## Text input

```bash
curl http://127.0.0.1:8000/api/summarize \
 -H 'Content-Type: application/json' \
 -d '{"transcript":"Regression predicts numerical values. Classification predicts class labels.","points":2,"quiz_count":0}'
```

## Media input

First install the optional media extra and FFmpeg. Example:

```bash
curl http://127.0.0.1:8000/api/transcribe \
 -F 'file=@lecture.mp4' -F 'model=tiny' -F 'language=en' -F 'points=6' -F 'quiz_count=4'
```

Leave language blank to auto-detect. Uploads are limited to 100 MB, 60 minutes and supported audio/video suffixes. Model options: tiny, base, small. Text input is limited to 250,000 characters. Points range 1–20 and quiz_count 0–10. A response may include fewer distinct summary points/questions than requested.

## Response fields

- language: detected language code or null for supplied text.
- summary: array of source-derived excerpts.
- quiz: array of objects with question, answer and source sentence.
- transcript: full recognized or supplied text.
- segments: ordered objects with start/end (seconds) and text; empty for plain text.
- chapters: groups of timestamped segments with start/end and notes.
- statistics: word and character counts, segment count, last recognized timestamp (duration_seconds) or null.
- method: extractive.

The API uses HTTP 400 for invalid or failed media processing, 403 for disallowed cross-origin writes, 413 for an oversized upload, 415 for unsupported suffixes and 422 for schema validation failures. The health endpoint does not test inference or download model weights. Results contain no guarantee of transcription or summary correctness. This is a local API and not a multi-user production service.
