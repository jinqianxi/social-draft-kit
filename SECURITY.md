# Security Policy

## Supported Versions

| Version | Supported |
| ------- | --------- |
| 0.3.x   | Yes       |
| 0.2.x   | Security fixes only |
| < 0.2   | No        |

## Security Design Guarantees

`social-draft-kit` is intentionally built as an **offline-first** preflight toolkit:

1. **Zero network I/O**: Neither the CLI (`social-draft`) nor the MCP server (`social-draft-mcp`) fetches external URLs, reads browser cookies, or touches publishing platform backends.
2. **Strict HTML whitelist**: `validate_html()` enforces a strict XML/HTML whitelist (`<section>`, `<h3>`, `<p>`, `<span leaf="">`) and an explicit allowlist of inline CSS declarations to block `<svg>`, `<script>`, event handlers, and `url(...)` injection.
3. **Path traversal & symlink guards**: `resolve_asset()` and `source_files()` reject absolute paths, symlinks, and relative paths escaping the package root.
4. **Privacy-safe risk reports**: `risk_check.py` never echoes raw phone numbers, emails, URLs, or untrusted filenames into generated Markdown reports.

## Reporting a Vulnerability

If you discover a security issue (for example, an HTML whitelist bypass, path traversal edge case, or privacy leak in risk reports), please open a [GitHub Security Advisory](https://github.com/jinqianxi/social-draft-kit/security/advisories/new) rather than posting exploit details in a public issue.
