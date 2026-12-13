# social-draft-kit

[中文文档](./README.zh-CN.md) · [**Try Live Offline Playground (Zero Install)**](https://jinqianxi.github.io/social-draft-kit/) · [Changelog](./CHANGELOG.md) · [Security Policy](./SECURITY.md)

[![CI](https://github.com/jinqianxi/social-draft-kit/actions/workflows/ci.yml/badge.svg)](https://github.com/jinqianxi/social-draft-kit/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](./LICENSE)

An offline dual-platform draft packager, strict WeChat HTML sanitizer, multi-theme cover/carousel card renderer, extensible risk preflight CLI, and zero-dependency **MCP Server** for **WeChat Official Account (微信公众号)** and **Xiaohongshu / Rednote (小红书)**.

Built for creators and AI Agent workflows (Codex, Claude Desktop, Cursor, etc.) who want deterministic, zero-network preflight checks before touching any publishing backend.

## Built-in Offline Themes (4 Styles)

Rendered 100% locally via Pillow from [`examples/sample-article.md`](./examples/sample-article.md) — no browser, no cloud image API. Try the interactive switcher on the [Live Demo](https://jinqianxi.github.io/social-draft-kit/).

| `forest` (Forest Ink) | `editorial` (Swiss Editorial) | `midnight` (Midnight Studio) | `warm-sand` (Warm Sand) |
| :---: | :---: | :---: | :---: |
| ![forest](./docs/assets/theme-forest-card.jpg) | ![editorial](./docs/assets/theme-editorial-card.jpg) | ![midnight](./docs/assets/theme-midnight-card.jpg) | ![warm-sand](./docs/assets/theme-warm-sand-card.jpg) |

## Key Features

- **Strict WeChat HTML Whitelist**: Compiles Markdown into bare inline-styled `<section><span leaf="">` HTML with UTF-8 BOM, code-block entity escaping, and strict tag/attribute/CSS validation—preventing broken styles when pasting into the WeChat editor.
- **Multi-Theme Offline Visual Rendering**: Switch between `forest`, `editorial`, `midnight`, and `warm-sand` to render WeChat paired covers (`2100×900` + `1080×1080`) and `1080×1440` (3:4) Xiaohongshu carousel JPEG cards with glyph-bound wrapping.
- **Privacy-Safe Risk Preflight + Custom Rules**: Scans Markdown, rendered HTML, and card texts offline for machine-moderation triggers, substantive risks, and expired notices—never leaking raw contacts or filenames—and supports team-specific `--rules <rules.json>` policies.
- **Local Image Compression & EXIF Privacy Stripping**: Automatically resizes oversized referenced local images (max 1440px), strips GPS/camera EXIF metadata, blocks symlinks/path traversal, and verifies every asset in the manifest.
- **Zero-Install Browser Playground & Local Preview Server (`social-draft serve`)**: Try Markdown → WeChat HTML copy, Canvas cover/card export, and risk preflight directly in the [browser](https://jinqianxi.github.io/social-draft-kit/) with zero data upload, or run `social-draft serve` locally.
- **Zero-Dependency MCP Server (`social-draft-mcp`)**: Exposes `build_draft_package`, `list_themes`, `check_wechat_manifest`, `check_xhs_manifest`, and `run_risk_check` over standard JSON-RPC 2.0 stdio.
- **Manifest & Path Safety**: Validates `wechat-draft-manifest.json` and `xhs-draft-manifest.json` with strict `save_draft` checks, dimension/format verification, and path-traversal / symlink guards.

## Installation

```bash
pip install git+https://github.com/jinqianxi/social-draft-kit.git@v0.4.0
# or download the prebuilt .whl from GitHub Releases, or for local development:
pip install -e .
```

> **Linux font note**: For Chinese glyph rendering on Linux/CI, install Noto CJK fonts (`sudo apt-get install -y fonts-noto-cjk`) or point `SOCIAL_DRAFT_FONT_SERIF` / `SOCIAL_DRAFT_FONT_SANS` to local `.ttf`/`.ttc` files.

## CLI Quick Start

```bash
# 1. List built-in themes
social-draft themes

# 2. Build & offline-validate a dual-platform draft package with theme + custom rules
social-draft build examples/sample-article.md \
  --theme editorial \
  --rules examples/custom-rules.json \
  --output ./output \
  --slug reading-notes

# 3. Standalone offline risk preflight (no image generation)
social-draft risk-check examples/sample-article.md \
  --platform 小红书 \
  --rules examples/custom-rules.json \
  --out ./risk-report.md

# 4. Validate manifests independently
social-draft check-wechat ./output/reading-notes/wechat-draft-manifest.json
social-draft check-xhs ./output/reading-notes/xhs-draft-manifest.json
```

## MCP Server Integration (Claude Desktop / Codex / Cursor)

```json
{
  "mcpServers": {
    "social-draft-kit": {
      "command": "social-draft-mcp"
    }
  }
}
```

## Development & Testing

```bash
python -m unittest discover -s tests -v
```

See [CONTRIBUTING.md](./CONTRIBUTING.md) for branch, PR, and automated Codex PR review (`.github/workflows/codex-pr-review.yml`) guidelines.

## License

MIT
