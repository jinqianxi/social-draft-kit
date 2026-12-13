"""Command-line interface for social-draft-kit."""
from __future__ import annotations

import argparse
import functools
import http.server
import re
import sys
from pathlib import Path

from . import __version__
from .content import parse_file, source_files
from .pipeline import build_and_verify
from .risk_check import write_report
from .themes import DEFAULT_THEME, THEMES
from .wechat_draft import check_wechat_manifest
from .xhs_draft import check_xhs_manifest


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog='social-draft',
        description='Offline dual-platform draft packager & preflight validator for WeChat & Xiaohongshu.',
    )
    parser.add_argument('--version', action='version', version=f'%(prog)s {__version__}')
    sub = parser.add_subparsers(dest='command', required=True)

    p_build = sub.add_parser('build', help='Generate WeChat + Xiaohongshu draft packages and run offline preflight.')
    p_build.add_argument('source', type=Path, help='Markdown/TXT file or directory containing editorial sources.')
    p_build.add_argument('--slug', help='Output package directory name (defaults to sanitized source stem).')
    p_build.add_argument('--output', type=Path, default=Path('output'), help='Parent output directory.')
    p_build.add_argument('--copy', type=Path, help='Optional reviewed Xiaohongshu copy JSON.')
    p_build.add_argument(
        '--theme',
        choices=sorted(THEMES),
        default=DEFAULT_THEME,
        help=f'Visual & HTML theme (default: {DEFAULT_THEME}).',
    )
    p_build.add_argument('--rules', type=Path, help='Optional custom risk-check JSON rules file.')
    p_build.add_argument('--no-optimize-images', action='store_true', help='Skip copying & EXIF-stripping referenced local images.')
    p_build.add_argument('--wechat-account', default='', help='Target WeChat Official Account name.')
    p_build.add_argument('--xhs-account', default='', help='Target Xiaohongshu account name.')

    p_serve = sub.add_parser('serve', help='Build a draft package and serve the local WeChat preview page over HTTP.')
    p_serve.add_argument('source', type=Path, help='Markdown/TXT file or directory.')
    p_serve.add_argument('--theme', choices=sorted(THEMES), default=DEFAULT_THEME, help='Visual & HTML theme.')
    p_serve.add_argument('--output', type=Path, default=Path('output'), help='Parent output directory.')
    p_serve.add_argument('--slug', help='Output package directory name.')
    p_serve.add_argument('--port', type=int, default=8765, help='Local preview HTTP port (default: 8765).')

    p_wx = sub.add_parser('check-wechat', help='Validate an existing WeChat draft manifest offline.')
    p_wx.add_argument('manifest', type=Path, help='Path to wechat-draft-manifest.json')

    p_xhs = sub.add_parser('check-xhs', help='Validate an existing Xiaohongshu draft manifest offline.')
    p_xhs.add_argument('manifest', type=Path, help='Path to xhs-draft-manifest.json')

    p_risk = sub.add_parser('risk-check', help='Run offline editorial risk preflight directly on Markdown/TXT.')
    p_risk.add_argument('source', type=Path, help='Markdown/TXT file or directory to scan.')
    p_risk.add_argument('--out', type=Path, default=Path('risk-check-report.md'), help='Output Markdown report path.')
    p_risk.add_argument('--platform', choices=('原稿', '公众号', '小红书'), default='原稿', help='Target platform label.')
    p_risk.add_argument('--rules', type=Path, help='Optional custom risk-check JSON rules file.')

    sub.add_parser('themes', help='List all built-in visual and WeChat HTML themes.')

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == 'build':
            slug = args.slug or re.sub(r'[^\w-]+', '-', args.source.stem).strip('-')[:80] or 'draft'
            target, wx_msg, xhs_msg = build_and_verify(
                args.source,
                args.output,
                slug,
                args.copy,
                args.wechat_account,
                args.xhs_account,
                theme=args.theme,
                rules_path=args.rules,
                optimize_images=not args.no_optimize_images,
            )
            print(f'Draft package ready: {target} (theme={args.theme})')
            print(wx_msg)
            print(xhs_msg)
            return 0
        if args.command == 'serve':
            slug = args.slug or re.sub(r'[^\w-]+', '-', args.source.stem).strip('-')[:80] or 'draft'
            target, wx_msg, xhs_msg = build_and_verify(
                args.source,
                args.output,
                slug,
                theme=args.theme,
            )
            print(f'Draft package ready: {target} (theme={args.theme})')
            print(wx_msg)
            print(xhs_msg)
            handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(target))
            with http.server.ThreadingHTTPServer(('127.0.0.1', args.port), handler) as httpd:
                print(f'Preview server running at http://127.0.0.1:{args.port}/wechat/preview.html (Ctrl+C to stop)')
                try:
                    httpd.serve_forever()
                except KeyboardInterrupt:
                    print('\nPreview server stopped.')
            return 0
        if args.command == 'check-wechat':
            print(check_wechat_manifest(args.manifest))
            return 0
        if args.command == 'check-xhs':
            print(check_xhs_manifest(args.manifest))
            return 0
        if args.command == 'risk-check':
            paths = source_files(args.source)
            surfaces = {}
            for i, path in enumerate(paths, 1):
                _, _, _, raw = parse_file(path)
                surfaces[f'{args.platform}·正文 {i}'] = raw
            args.out.parent.mkdir(parents=True, exist_ok=True)
            write_report(args.out, surfaces, custom_rules_path=args.rules)
            print(f'Risk report written: {args.out}')
            return 0
        if args.command == 'themes':
            for key in sorted(THEMES):
                t = THEMES[key]
                print(f'{t.name:10s}  {t.label} — {t.description}')
            return 0
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(f'Preflight failed: {exc}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
