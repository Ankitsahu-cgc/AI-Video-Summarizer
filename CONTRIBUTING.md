# Contributing

Thanks for helping maintain AI Video Summarizer. This project prioritizes useful local study workflows, low-resource operation, accessible controls, reproducibility, and honest output quality.

1. Open an issue describing the user problem, expected behavior and a minimal reproduction. For sensitive vulnerabilities, follow SECURITY.md instead of filing a public issue.
2. Fork the repository and create a descriptive branch.
3. Install the development extra with `python -m pip install -e ".[dev]"`.
4. Add or update tests, run `python -m unittest discover -s tests -v`, and update the README or changelog when behavior changes.
5. Open a pull request explaining the change, limitations, testing performed and any new dependencies.

Please use synthetic text or media you are authorized to share. Never commit API tokens, private recordings, personally identifiable data, model weights or generated caches. Make model downloads opt-in. Avoid silently truncating input or inventing claims about recognition quality.

For UI changes, check desktop and narrow screen layouts plus keyboard navigation. For translation or language work, include examples from that language and note known limitations. Keep pull requests reasonably scoped, respond to review, and prefer the simplest maintainable solution.

Participation must be respectful and inclusive. Harassment, threats and disclosure of others' private information are unacceptable. Maintainers may moderate interactions that undermine a safe collaboration environment.
