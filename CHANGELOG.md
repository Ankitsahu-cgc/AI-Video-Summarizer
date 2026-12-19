# Changelog

## 2.0.0

- Replaced the prototype Gradio entry point with a responsive localhost FastAPI workspace, CLI and reusable Python package.
- Replaced eager Transformer summarizer initialization with dependency-free extractive notes that sample the complete transcript. This is a deliberate behavior change: summaries are selected source excerpts, not abstractive prose.
- Removed silent 90-second audio and five-chunk summary limits; added explicit bounded media and transcript limits.
- Added isolated temporary media processing, decoder error checks, lazy CPU Whisper models, timestamped chapters, deterministic cloze quizzes and SRT/Markdown/JSON exports.
- Browser print-to-PDF replaces the older ReportLab export for better support of browser-installed fonts.
- Moved optional authorized YouTube input to CLI-only, with single-video and size/duration restrictions.
- Added automated tests, GitHub Actions, Docker configuration, MIT licensing and contribution/security guides.
- The historical notebook is retained as-is. Prototype helper modules are superseded by the package; old import-level helper names are no longer supported.
