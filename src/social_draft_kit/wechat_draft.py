"""Offline validator for WeChat Official Account draft packages."""
from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

from .layout import validate_html


def resolve_asset(root: Path, value: object) -> Path:
    if not isinstance(value, str) or not value or Path(value).is_absolute():
        raise ValueError('Manifest asset path must be a non-empty relative path.')
    path = (root / value).resolve(strict=True)
    if root not in path.parents or not path.is_file():
        raise ValueError(f'Asset path escapes package root or does not exist: {value}')
    return path


def check_wechat_manifest(manifest: Path) -> str:
    manifest = Path(manifest)
    data = json.loads(manifest.read_text(encoding='utf-8'))
    if data.get('action') != 'save_draft':
        raise ValueError('WeChat manifest action must be "save_draft".')
    for field, limit in [('title', 64), ('digest', 120)]:
        value = data.get(field)
        if not isinstance(value, str) or not 0 < len(value.strip()) <= limit:
            raise ValueError(f'WeChat {field} is empty or exceeds {limit} characters.')
    if not all(isinstance(data.get(field), str) for field in ('author', 'account')):
        raise ValueError('WeChat manifest must contain string "author" and "account" fields.')
    root = manifest.resolve().parent
    validate_html(resolve_asset(root, data['body_html']))
    for field, size in [('cover_wide', (2100, 900)), ('cover_square', (1080, 1080))]:
        with Image.open(resolve_asset(root, data[field])) as cover:
            if cover.size != size or cover.format != 'JPEG':
                raise ValueError(f'{field} must be a {size[0]}x{size[1]} JPEG image.')
            cover.verify()
    assets = data.get('assets', [])
    if assets:
        if not isinstance(assets, list):
            raise ValueError('WeChat manifest "assets" must be a list.')
        for item in assets:
            if not isinstance(item, dict) or not isinstance(item.get('output'), str):
                raise ValueError('Each WeChat asset entry must contain an "output" relative path.')
            with Image.open(resolve_asset(root, item['output'])) as img:
                if img.format not in {'JPEG', 'PNG', 'WEBP'}:
                    raise ValueError(f'Unsupported WeChat asset format: {img.format}')
                img.verify()
    return 'WeChat offline preflight passed (save_draft).'
