# social-draft-kit

[中文文档](./README.zh-CN.md)

An offline dual-platform draft packager, strict WeChat HTML sanitizer, editorial cover/carousel card renderer, and risk preflight CLI for **WeChat Official Account (微信公众号)** and **Xiaohongshu / Rednote (小红书)**.

Built for creators and AI Agent workflows who want deterministic, zero-network preflight checks before touching any publishing backend.

## Why `social-draft-kit`?

- **Strict WeChat HTML Whitelist**: Compiles Markdown into bare inline-styled `<section><span leaf="">` HTML with UTF-8 BOM, code-block entity escaping, and strict tag/attribute/CSS validation—preventing broken styles when pasting into the WeChat editor.
- **Offline Visual Rendering**: Generates WeChat paired covers (`2100×900` wide + `1080×1080` square) and `1080×1440` (3:4) Xiaohongshu carousel JPEG cards locally using Pillow with automatic glyph-bound line wrapping and procedural ink-ridge artwork.
- **Privacy-Safe Risk Preflight**: Scans Markdown, rendered HTML, and card texts offline for machine-moderation triggers, substantive compliance risks, and expired recruitment notices—without fetching external URLs or leaking raw contacts/filenames into reports.
- **Manifest & Path Safety**: Validates `wechat-draft-manifest.json` and `xhs-draft-manifest.json` with strict `save_draft` checks, dimension/format verification, and path-traversal / symlink guards.
- **CI & Codex-Ready**: Ships with GitHub Actions matrix tests and a ready-to-enable `openai/codex-action@v1` automated PR review workflow.

## Installation

```bash
pip install -e .
```

> **Linux font note**: For Chinese glyph rendering on Linux/CI, install Noto CJK fonts (`sudo apt-get install -y fonts-noto-cjk`) or point `SOCIAL_DRAFT_FONT_SERIF` / `SOCIAL_DRAFT_FONT_SANS` to local `.ttf`/`.ttc` files.

## Quick Start

Build and offline-validate a dual-platform draft package from a Markdown file:

```bash
social-draft build examples/sample-article.md --output ./output --slug reading-notes
```

Validate existing manifests independently:

```bash
social-draft check-wechat ./output/reading-notes/wechat-draft-manifest.json
social-draft check-xhs ./output/reading-notes/xhs-draft-manifest.json
```

### Generated Package Layout

```text
output/reading-notes/
├── wechat/
│   ├── article.html            # UTF-8 BOM, strict whitelist HTML
│   ├── preview.html            # Local one-click copy preview
│   ├── cover-wide.jpg          # 2100x900 JPEG
│   └── cover-square.jpg        # 1080x1080 JPEG
├── xhs/
│   ├── copy.md                 # Candidate titles, body & hashtags
│   └── card-01.jpg .. card-06.jpg  # 1080x1440 (3:4) JPEG cards
├── wechat-draft-manifest.json
├── xhs-draft-manifest.json
└── risk-check-report.md        # Offline editorial risk preflight report
```

## Development & Testing

```bash
python -m unittest discover -s tests -v
```

See [CONTRIBUTING.md](./CONTRIBUTING.md) for branch, PR, and automated Codex review workflow guidelines.

## License

MIT
