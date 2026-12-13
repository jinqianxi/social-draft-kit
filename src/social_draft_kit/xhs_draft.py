"""Offline validator for Xiaohongshu (Rednote) draft packages."""
from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

from .wechat_draft import resolve_asset

ALLOWED_IMAGE_FORMATS = {'JPEG', 'PNG', 'WEBP'}
MAX_TITLE_LEN = 20
MAX_BODY_LEN = 1000
MAX_IMAGES = 18


def check_xhs_manifest(manifest: Path) -> str:
    manifest = Path(manifest)
    data = json.loads(manifest.read_text(encoding='utf-8'))
    if data.get('action') != 'save_draft':
        raise ValueError('Xiaohongshu manifest action must be "save_draft".')

    title = data.get('title')
    if not isinstance(title, str) or not 0 < len(title.strip()) <= MAX_TITLE_LEN:
        raise ValueError(f'Xiaohongshu title is empty or exceeds {MAX_TITLE_LEN} characters.')

    body = data.get('body')
    if not isinstance(body, str) or not 0 < len(body.strip()) <= MAX_BODY_LEN:
        raise ValueError(f'Xiaohongshu body is empty or exceeds {MAX_BODY_LEN} characters.')

    if not isinstance(data.get('account'), str):
        raise ValueError('Xiaohongshu manifest must contain string "account" field.')

    tags = data.get('tags')
    if not isinstance(tags, list) or not all(isinstance(t, str) and t.strip() for t in tags):
        raise ValueError('Xiaohongshu tags must be a list of non-empty strings.')

    images = data.get('images')
    if not isinstance(images, list) or not 1 <= len(images) <= MAX_IMAGES:
        raise ValueError(f'Xiaohongshu images must contain between 1 and {MAX_IMAGES} items.')

    root = manifest.resolve().parent
    for rel_path in images:
        asset_path = resolve_asset(root, rel_path)
        with Image.open(asset_path) as image:
            if image.format not in ALLOWED_IMAGE_FORMATS:
                raise ValueError(f'Unsupported Xiaohongshu image format for {rel_path}: {image.format}')
            width, height = image.size
            if width < 300 or height < 300:
                raise ValueError(f'Xiaohongshu image {rel_path} is too small: {width}x{height}')
            image.verify()

    return f'Xiaohongshu offline preflight passed ({len(images)} images, save_draft).'
