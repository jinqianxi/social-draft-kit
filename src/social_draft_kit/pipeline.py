"""Build and offline-validate both WeChat Official Account and Xiaohongshu draft packages."""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import tempfile
from pathlib import Path

from .content import parse_file, prepare_copy, short, source_files
from .images import optimize_local_images
from .layout import render_package
from .risk_check import write_report
from .themes import DEFAULT_THEME
from .wechat_draft import check_wechat_manifest
from .xhs_draft import check_xhs_manifest

MIN_FREE_BYTES = 100 * 1024 * 1024  # 100 MiB safety floor


def _write_json(path: Path, obj: dict[str, object]) -> None:
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def _disk_guard(where: Path, min_free_bytes: int = MIN_FREE_BYTES) -> None:
    if shutil.disk_usage(where).free < min_free_bytes:
        raise ValueError('Insufficient free disk space to safely write draft package.')


def _tree_digest(folder: Path) -> dict[Path, bytes]:
    return {
        p.relative_to(folder): hashlib.sha256(p.read_bytes()).digest()
        for p in folder.rglob('*')
        if p.is_file()
    }


def generate(
    source: Path,
    output: Path,
    slug: str,
    copy_path: Path | None = None,
    wechat_account: str = '',
    xhs_account: str = '',
    *,
    theme: str = DEFAULT_THEME,
    rules_path: Path | None = None,
    optimize_images: bool = True,
) -> Path:
    source = Path(source)
    output = Path(output)
    if not re.fullmatch(r'[\w-]{1,80}', slug) or slug in {'.', '..'}:
        raise ValueError('Slug may only contain letters, digits, underscores, hyphens (max 80 chars).')

    paths = source_files(source)
    parts = [parse_file(p) for p in paths]
    meta, title, first_blocks, _ = parts[0]
    blocks = list(first_blocks)
    for _, subtitle, extra, _ in parts[1:]:
        blocks.extend([('heading', subtitle), *extra])
    if not blocks:
        raise ValueError('Source contains only headings or blank lines; add body content.')

    copy = prepare_copy(title, blocks, copy_path, paths)
    titles = copy['title_candidates']
    tags = copy['tags']
    cards = copy['card_texts']
    body_text = copy['body']

    for field in (titles, tags, cards):
        if not isinstance(field, list) or not field or not all(isinstance(t, str) and t.strip() for t in field):
            raise ValueError('title_candidates, tags, and card_texts must be non-empty string lists.')
    if not isinstance(body_text, str) or not body_text.strip() or not 4 <= len(cards) <= 6:
        raise ValueError('Xiaohongshu body and 4 to 6 card_texts are required.')

    output.mkdir(parents=True, exist_ok=True)
    _disk_guard(output)
    target = output / slug
    if target.is_symlink():
        raise ValueError('Target output directory must not be a symlink.')

    with tempfile.TemporaryDirectory(dir=output, prefix='.draft-') as temp:
        root = Path(temp) / 'package'
        root.mkdir()
        wx_blocks = list(blocks)
        if meta.get('date'):
            wx_blocks.insert(0, ('quote', '原稿日期：' + meta['date']))
        display_title = short(title, 64)
        render_package(root, display_title, wx_blocks, cards, theme=theme)
        optimized_assets = optimize_local_images(paths, root / 'wechat' / 'assets') if optimize_images else []

        first = next((s for kind, s in blocks if kind == 'paragraph' and len(s) > 15), blocks[0][1])
        wx = dict(
            action='save_draft',
            account=wechat_account,
            theme=theme,
            title=display_title,
            author=meta.get('author', ''),
            digest=short(first, 120),
            body_html='wechat/article.html',
            cover_wide='wechat/cover-wide.jpg',
            cover_square='wechat/cover-square.jpg',
            assets=optimized_assets,
        )
        xhs = dict(
            action='save_draft',
            account=xhs_account,
            theme=theme,
            title=short(titles[0], 20),
            **copy,
            images=[f'xhs/card-{i:02d}.jpg' for i in range(1, len(cards) + 1)],
        )
        _write_json(root / 'wechat-draft-manifest.json', wx)
        _write_json(root / 'xhs-draft-manifest.json', xhs)
        (root / 'xhs' / 'copy.md').write_text(
            '## 备选标题\n\n'
            + '\n'.join('- ' + t for t in titles)
            + '\n\n## 正文\n\n'
            + body_text
            + '\n\n'
            + ' '.join('#' + t for t in tags)
            + '\n',
            encoding='utf-8',
        )

        surfaces: dict[str, str] = {f'原稿·正文 {i}': part[3] for i, part in enumerate(parts, 1)}
        for i, path in enumerate(paths, 1):
            date_hint = re.match(r'\d{4}-\d{2}-\d{2}', path.stem)
            if date_hint:
                surfaces[f'原稿·来源日期 {i}'] = date_hint.group()
        surfaces.update(
            {
                '公众号·标题': wx['title'],
                '公众号·封面 1': display_title,
                '公众号·封面 2': cards[0].splitlines()[0],
                '公众号·摘要': wx['digest'],
                '公众号·正文': '\n'.join(t for _, t in wx_blocks),
                '小红书·备选标题': '\n'.join(titles),
                '小红书·正文': body_text,
                '小红书·标签': ' '.join(tags),
            }
        )
        surfaces.update({f'小红书·卡片 {i}': t for i, t in enumerate(cards, 1)})
        write_report(root / 'risk-check-report.md', surfaces, custom_rules_path=rules_path)
        _disk_guard(output)

        if target.exists():
            if not target.is_dir() or _tree_digest(target) != _tree_digest(root):
                raise ValueError(
                    'A draft package with this slug already exists with different content. '
                    'Choose a different --slug to preserve both versions.'
                )
        else:
            root.rename(target)

    return target


def build_and_verify(
    source: Path,
    output: Path,
    slug: str,
    copy_path: Path | None = None,
    wechat_account: str = '',
    xhs_account: str = '',
    *,
    theme: str = DEFAULT_THEME,
    rules_path: Path | None = None,
    optimize_images: bool = True,
) -> tuple[Path, str, str]:
    target = generate(
        source,
        output,
        slug,
        copy_path,
        wechat_account,
        xhs_account,
        theme=theme,
        rules_path=rules_path,
        optimize_images=optimize_images,
    )
    wx_msg = check_wechat_manifest(target / 'wechat-draft-manifest.json')
    xhs_msg = check_xhs_manifest(target / 'xhs-draft-manifest.json')
    return target, wx_msg, xhs_msg
