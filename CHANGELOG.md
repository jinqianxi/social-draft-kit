# Changelog

All notable changes to `social-draft-kit` are documented in this file.

## [0.3.0] - 2026-12-13

### Added
- **4 built-in offline visual & WeChat HTML themes** (`forest`, `editorial`, `midnight`, `warm-sand`) via `--theme` in CLI and `theme` in MCP, plus `social-draft themes` and MCP `list_themes`.
- **Custom risk-preflight rules** via `--rules <file.json>` (CLI) and `rules_path` (MCP) supporting `watchlist_terms` and `high_risk_patterns` with full negation-context filtering.
- **Interactive GitHub Pages demo** (`docs/index.html` + `.github/workflows/pages.yml`) with live theme preview switcher and one-click copy snippets.
- **Governance & security docs**: `SECURITY.md`, `CHANGELOG.md`, and `.github/PULL_REQUEST_TEMPLATE.md`.

### Fixed
- Bounded `warm-sand` arch artwork strictly inside the lower artwork box so concentric arcs never overlap card body text.

## [0.2.0] - 2026-12-13

### Added
- Zero-dependency JSON-RPC 2.0 stdio **MCP Server** (`social-draft-mcp`) exposing `build_draft_package`, `check_wechat_manifest`, `check_xhs_manifest`, and `run_risk_check`.
- Real offline-rendered cover and card preview images in `docs/assets/` and bilingual READMEs.
- End-to-end MCP stdio smoke test in GitHub Actions CI.

## [0.1.0] - 2026-12-13

### Added
- Initial release of `social-draft-kit` with strict WeChat HTML whitelist compiler/validator, Pillow offline cover & 3:4 card renderer, privacy-safe editorial risk preflight, WeChat/Xiaohongshu manifest validators, standalone `social-draft risk-check` subcommand, and `openai/codex-action@v1` PR review workflow.
