"""Offline image optimizer with EXIF privacy stripping and path-traversal guards."""
from __future__ import annotations

import re
from pathlib import Path

from PIL import Image, ImageOps

IMAGE_LINK_RE = re.compile(r'!\[([^\]]*)\]\(([^)\s]+)(?:\s+"[^"]*")?\)')
ALLOWED_EXTS = {'.jpg', '.jpeg', '.png', '.webp'}


def extract_local_images(raw_markdown: str) -> list[tuple[str, str]]:
    """Return (alt, relative_path) pairs for local image references in Markdown."""
    found: list[tuple[str, str]] = []
    for match in IMAGE_LINK_RE.finditer(raw_markdown):
        alt = match.group(1).strip()
        target = match.group(2).strip().strip('<>')
        if not target or re.match(r'^(?:https?:|data:|mailto:)', target, re.I):
            continue
        found.append((alt, target))
    return found


def optimize_local_images(
    source_paths: list[Path],
    dest_dir: Path,
    *,
    max_width: int = 1440,
    quality: int = 86,
) -> list[dict[str, object]]:
    """Copy, resize, strip EXIF/GPS metadata, and compress local Markdown images safely.

    Only relative paths residing inside each source file's directory (non-symlink) are processed.
    Missing image files are skipped cleanly so caption-only Markdown still builds offline.
    """
    dest_dir = Path(dest_dir)
    results: list[dict[str, object]] = []
    seen_sources: set[Path] = set()
    counter = 0

    for src_file in source_paths:
        src_file = Path(src_file)
        base_dir = src_file.resolve().parent
        raw = src_file.read_text(encoding='utf-8-sig')
        for alt, rel in extract_local_images(raw):
            rel_path = Path(rel)
            if rel_path.is_absolute():
                raise ValueError(f'Local image path must be relative, not absolute: {rel}')
            candidate = base_dir / rel_path
            if candidate.is_symlink():
                raise ValueError(f'Symlinked local image is not allowed: {rel}')
            if not candidate.exists():
                continue
            resolved = candidate.resolve(strict=True)
            if base_dir not in resolved.parents:
                raise ValueError(f'Local image path escapes source directory: {rel}')
            if not resolved.is_file() or resolved.suffix.lower() not in ALLOWED_EXTS:
                continue
            if resolved in seen_sources:
                continue
            seen_sources.add(resolved)

            dest_dir.mkdir(parents=True, exist_ok=True)
            counter += 1
            out_name = f'img-{counter:02d}.jpg'
            out_path = dest_dir / out_name

            with Image.open(resolved) as img:
                img = ImageOps.exif_transpose(img)
                if img.mode in ('RGBA', 'LA', 'P'):
                    bg = Image.new('RGB', img.size, '#FFFFFF')
                    converted = img.convert('RGBA')
                    bg.paste(converted, mask=converted.split()[-1])
                    rgb = bg
                else:
                    rgb = img.convert('RGB')

                if rgb.width > max_width:
                    new_h = max(1, round(rgb.height * (max_width / rgb.width)))
                    rgb = rgb.resize((max_width, new_h), Image.Resampling.LANCZOS)

                # Re-encoding from pixel buffer strips EXIF / GPS / camera serial metadata.
                clean = Image.new('RGB', rgb.size)
                clean.putdata(list(rgb.getdata()))
                clean.save(out_path, 'JPEG', quality=quality, optimize=True, progressive=True)

            results.append(
                {
                    'alt': alt,
                    'source_rel': rel,
                    'output': f'wechat/assets/{out_name}',
                    'width': clean.width,
                    'height': clean.height,
                    'bytes': out_path.stat().st_size,
                    'exif_stripped': True,
                }
            )
    return results
