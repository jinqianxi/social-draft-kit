# Contributing to `social-draft-kit`

Thank you for your interest in contributing!

## Development Workflow

1. Fork the repository and create a feature branch from `main` (e.g., `feat/custom-card-theme` or `fix/html-escape`).
2. Install in editable mode:
   ```bash
   pip install -e .
   ```
3. Run the full unit test suite before opening a PR:
   ```bash
   python -m unittest discover -s tests -v
   ```
4. Keep commits focused and descriptive (Conventional Commits style preferred, e.g., `feat: ...`, `fix: ...`, `test: ...`).

## Automated Checks

- Every pull request runs the cross-version Python CI test suite and CLI smoke test.
- Pull requests also support automated code review via `.github/workflows/codex-pr-review.yml` (`openai/codex-action@v1`) when configured by maintainers.

## Privacy & Security Rules

- Never commit real personal contact info, private account names, cookies, API keys, or proprietary business drafts into `examples/` or `tests/`.
- Keep `risk_check.py` strictly privacy-safe: never echo raw phone numbers, emails, URLs, or untrusted filenames into generated reports.
