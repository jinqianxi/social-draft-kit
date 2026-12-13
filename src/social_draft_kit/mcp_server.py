"""Zero-dependency Model Context Protocol (MCP) stdio server for social-draft-kit.

Exposes offline WeChat & Xiaohongshu draft packaging, theme listing, manifest validation,
and privacy-safe risk preflight tools to Claude Desktop, Codex, Cursor, and other MCP hosts.
"""
from __future__ import annotations

import json
import re
import sys
import tempfile
from pathlib import Path
from typing import Any, TextIO

from . import __version__
from .content import parse_file, source_files
from .pipeline import build_and_verify
from .risk_check import write_report
from .themes import DEFAULT_THEME, THEMES
from .wechat_draft import check_wechat_manifest
from .xhs_draft import check_xhs_manifest

PROTOCOL_VERSION = '2024-11-05'

TOOLS: list[dict[str, Any]] = [
    {
        'name': 'build_draft_package',
        'description': (
            'Generate offline WeChat Official Account (strict whitelist HTML + paired covers) '
            'and Xiaohongshu (3:4 carousel cards + copy) draft packages from a Markdown/TXT source, '
            'and run both offline preflight validators plus risk check.'
        ),
        'inputSchema': {
            'type': 'object',
            'properties': {
                'source': {'type': 'string', 'description': 'Path to a Markdown/TXT file or source directory.'},
                'output': {'type': 'string', 'description': 'Parent output directory.', 'default': 'output'},
                'slug': {'type': 'string', 'description': 'Optional output folder slug.'},
                'theme': {
                    'type': 'string',
                    'enum': sorted(THEMES),
                    'default': DEFAULT_THEME,
                    'description': 'Built-in visual & WeChat HTML theme.',
                },
                'rules_path': {'type': 'string', 'description': 'Optional path to custom JSON risk-check rules.'},
                'wechat_account': {'type': 'string', 'description': 'Optional target WeChat account name.', 'default': ''},
                'xhs_account': {'type': 'string', 'description': 'Optional target Xiaohongshu account name.', 'default': ''},
            },
            'required': ['source'],
        },
    },
    {
        'name': 'list_themes',
        'description': 'List all built-in offline visual and WeChat HTML themes supported by social-draft-kit.',
        'inputSchema': {'type': 'object', 'properties': {}},
    },
    {
        'name': 'check_wechat_manifest',
        'description': 'Offline-validate a WeChat Official Account draft manifest (HTML whitelist, BOM, cover JPEG dimensions, path safety).',
        'inputSchema': {
            'type': 'object',
            'properties': {
                'manifest': {'type': 'string', 'description': 'Path to wechat-draft-manifest.json'},
            },
            'required': ['manifest'],
        },
    },
    {
        'name': 'check_xhs_manifest',
        'description': 'Offline-validate a Xiaohongshu draft manifest (title/body limits, image formats/sizes, path safety).',
        'inputSchema': {
            'type': 'object',
            'properties': {
                'manifest': {'type': 'string', 'description': 'Path to xhs-draft-manifest.json'},
            },
            'required': ['manifest'],
        },
    },
    {
        'name': 'run_risk_check',
        'description': (
            'Run privacy-safe offline editorial risk preflight on raw text or a Markdown/TXT file '
            'for WeChat Official Account or Xiaohongshu, returning the Markdown report.'
        ),
        'inputSchema': {
            'type': 'object',
            'properties': {
                'text': {'type': 'string', 'description': 'Raw draft text or HTML to inspect.'},
                'source': {'type': 'string', 'description': 'Optional path to Markdown/TXT file or directory (used if text is omitted).'},
                'platform': {
                    'type': 'string',
                    'enum': ['原稿', '公众号', '小红书'],
                    'default': '小红书',
                    'description': 'Target platform surface label.',
                },
                'rules_path': {'type': 'string', 'description': 'Optional path to custom JSON risk-check rules.'},
            },
        },
    },
]


def call_tool(name: str, arguments: dict[str, Any]) -> tuple[str, bool]:
    try:
        if name == 'list_themes':
            items = [
                {
                    'name': t.name,
                    'label': t.label,
                    'description': t.description,
                    'paper': t.paper,
                    'ink': t.ink,
                    'accent': t.accent,
                }
                for _, t in sorted(THEMES.items())
            ]
            return json.dumps(items, ensure_ascii=False, indent=2), False

        if name == 'build_draft_package':
            source = Path(arguments['source'])
            output = Path(arguments.get('output') or 'output')
            raw_slug = arguments.get('slug') or re.sub(r'[^\w-]+', '-', source.stem).strip('-')[:80] or 'draft'
            theme = str(arguments.get('theme') or DEFAULT_THEME)
            rules_path = Path(arguments['rules_path']) if arguments.get('rules_path') else None
            target, wx_msg, xhs_msg = build_and_verify(
                source,
                output,
                raw_slug,
                wechat_account=str(arguments.get('wechat_account') or ''),
                xhs_account=str(arguments.get('xhs_account') or ''),
                theme=theme,
                rules_path=rules_path,
            )
            payload = {
                'package_dir': str(target),
                'theme': theme,
                'wechat_check': wx_msg,
                'xhs_check': xhs_msg,
                'risk_report': str(target / 'risk-check-report.md'),
            }
            return json.dumps(payload, ensure_ascii=False, indent=2), False

        if name == 'check_wechat_manifest':
            msg = check_wechat_manifest(Path(arguments['manifest']))
            return msg, False

        if name == 'check_xhs_manifest':
            msg = check_xhs_manifest(Path(arguments['manifest']))
            return msg, False

        if name == 'run_risk_check':
            platform = arguments.get('platform') or '小红书'
            if platform not in ('原稿', '公众号', '小红书'):
                raise ValueError('platform must be one of 原稿, 公众号, 小红书')
            rules_path = Path(arguments['rules_path']) if arguments.get('rules_path') else None
            surfaces: dict[str, str] = {}
            if isinstance(arguments.get('text'), str) and arguments['text'].strip():
                surfaces[f'{platform}·正文'] = arguments['text']
            elif arguments.get('source'):
                for i, path in enumerate(source_files(Path(arguments['source'])), 1):
                    _, _, _, raw = parse_file(path)
                    surfaces[f'{platform}·正文 {i}'] = raw
            else:
                raise ValueError('Provide either "text" or "source" for run_risk_check.')
            with tempfile.TemporaryDirectory() as tmp:
                report_path = Path(tmp) / 'risk-check-report.md'
                write_report(report_path, surfaces, custom_rules_path=rules_path)
                return report_path.read_text(encoding='utf-8'), False

        return f'Unknown tool: {name}', True
    except (ValueError, OSError, KeyError, TypeError) as exc:
        return f'Tool error ({name}): {exc}', True


def handle_message(msg: dict[str, Any]) -> dict[str, Any] | None:
    method = msg.get('method')
    req_id = msg.get('id')
    params = msg.get('params') or {}

    if method == 'notifications/initialized':
        return None

    if method == 'initialize':
        client_version = params.get('protocolVersion') or PROTOCOL_VERSION
        return {
            'jsonrpc': '2.0',
            'id': req_id,
            'result': {
                'protocolVersion': client_version if isinstance(client_version, str) else PROTOCOL_VERSION,
                'capabilities': {'tools': {}},
                'serverInfo': {'name': 'social-draft-kit', 'version': __version__},
            },
        }

    if method == 'ping':
        return {'jsonrpc': '2.0', 'id': req_id, 'result': {}}

    if method == 'tools/list':
        return {'jsonrpc': '2.0', 'id': req_id, 'result': {'tools': TOOLS}}

    if method == 'tools/call':
        tool_name = params.get('name', '')
        arguments = params.get('arguments') or {}
        if not isinstance(arguments, dict):
            return {
                'jsonrpc': '2.0',
                'id': req_id,
                'error': {'code': -32602, 'message': 'Tool arguments must be a JSON object.'},
            }
        text, is_error = call_tool(tool_name, arguments)
        return {
            'jsonrpc': '2.0',
            'id': req_id,
            'result': {
                'content': [{'type': 'text', 'text': text}],
                'isError': is_error,
            },
        }

    if req_id is None:
        return None
    return {
        'jsonrpc': '2.0',
        'id': req_id,
        'error': {'code': -32601, 'message': f'Method not found: {method}'},
    }


def serve_stdio(stdin: TextIO = sys.stdin, stdout: TextIO = sys.stdout) -> int:
    for line in stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError as exc:
            resp = {
                'jsonrpc': '2.0',
                'id': None,
                'error': {'code': -32700, 'message': f'Parse error: {exc}'},
            }
            stdout.write(json.dumps(resp, ensure_ascii=False) + '\n')
            stdout.flush()
            continue
        if not isinstance(msg, dict):
            continue
        response = handle_message(msg)
        if response is not None:
            stdout.write(json.dumps(response, ensure_ascii=False) + '\n')
            stdout.flush()
    return 0


def main() -> int:
    return serve_stdio()


if __name__ == '__main__':
    sys.exit(main())
