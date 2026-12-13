# social-draft-kit

[中文文档](./README.zh-CN.md)

[![CI](https://github.com/jinqianxi/social-draft-kit/actions/workflows/ci.yml/badge.svg)](https://github.com/jinqianxi/social-draft-kit/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](./LICENSE)

An offline dual-platform draft packager, strict WeChat HTML sanitizer, editorial cover/carousel card renderer, risk preflight CLI, and zero-dependency **MCP Server** for **WeChat Official Account (微信公众号)** and **Xiaohongshu / Rednote (小红书)**.

Built for creators and AI Agent workflows (Codex, Claude Desktop, Cursor, etc.) who want deterministic, zero-network preflight checks before touching any publishing backend.

## Offline Visual Output Preview

Generated 100% locally via Pillow from [`examples/sample-article.md`](./examples/sample-article.md) (no browser, no cloud API):

| WeChat Wide Cover (`2100×900`) | WeChat Square Cover (`1080×1080`) |
| :---: | :---: |
| ![WeChat Wide Cover](./docs/assets/wechat-cover-wide.jpg) | ![WeChat Square Cover](./docs/assets/wechat-cover-square.jpg) |

| Xiaohongshu Card 01 (`1080×1440`) | Xiaohongshu Card 02 (`1080×1440`) |
| :---: | :---: |
| ![Xiaohongshu Card 01](./docs/assets/xhs-card-01.jpg) | ![Xiaohongshu Card 02](./docs/assets/xhs-card-02.jpg) |

## Key Features

- **Strict WeChat HTML Whitelist**: Compiles Markdown into bare inline-styled `<section><span leaf="">` HTML with UTF-8 BOM, code-block entity escaping, and strict tag/attribute/CSS validation—preventing broken styles when pasting into the WeChat editor.
- **Offline Visual Rendering**: Generates WeChat paired covers (`2100×900` wide + `1080×1080` square) and `1080×1440` (3:4) Xiaohongshu carousel JPEG cards locally using Pillow with glyph-bound line wrapping and procedural ink-ridge artwork.
- **Privacy-Safe Risk Preflight**: Scans Markdown, rendered HTML, and card texts offline for machine-moderation triggers, substantive compliance risks, and expired recruitment notices—without fetching external URLs or leaking raw contacts/filenames into reports.
- **Zero-Dependency MCP Server (`social-draft-mcp`)**: Exposes `build_draft_package`, `check_wechat_manifest`, `check_xhs_manifest`, and `run_risk_check` over standard JSON-RPC 2.0 stdio so AI Agents can validate drafts natively.
- **Manifest & Path Safety**: Validates `wechat-draft-manifest.json` and `xhs-draft-manifest.json` with strict `save_draft` checks, dimension/format verification, and path-traversal / symlink guards.

## Installation

```bash
pip install git+https://github.com/jinqianxi/social-draft-kit.git@v0.2.0
# or for local development:
pip install -e .
```

> **Linux font note**: For Chinese glyph rendering on Linux/CI, install Noto CJK fonts (`sudo apt-get install -y fonts-noto-cjk`) or point `SOCIAL_DRAFT_FONT_SERIF` / `SOCIAL_DRAFT_FONT_SANS` to local `.ttf`/`.ttc` files.

## CLI Quick Start

Build and offline-validate a dual-platform draft package from a Markdown file:

```bash
social-draft build examples/sample-article.md --output ./output --slug reading-notes
```

Run standalone offline risk preflight without generating images:

```bash
social-draft risk-check examples/sample-article.md --platform 小红书 --out ./risk-report.md
```

Validate existing manifests independently:

```bash
social-draft check-wechat ./output/reading-notes/wechat-draft-manifest.json
social-draft check-xhs ./output/reading-notes/xhs-draft-manifest.json
```

## MCP Server Integration (Claude Desktop / Codex / Cursor)

Add `social-draft-mcp` to your MCP client configuration:

```json
{
  "mcpServers": {
    "social-draft-kit": {
      "command": "social-draft-mcp"
    }
  }
}
```

Available MCP tools:
- `build_draft_package`: Markdown/TXT → WeChat HTML + covers + Xiaohongshu cards + risk report + manifest checks.
- `run_risk_check`: Privacy-safe offline editorial risk preflight on raw text or files.
- `check_wechat_manifest` / `check_xhs_manifest`: Strict manifest and asset guards.

## Development & Testing

```bash
python -m unittest discover -s tests -v
```

See [CONTRIBUTING.md](./CONTRIBUTING.md) for branch, PR, and automated Codex PR review (`.github/workflows/codex-pr-review.yml`) guidelines.

## License

MIT
