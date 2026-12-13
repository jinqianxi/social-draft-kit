"""Offline WeChat HTML sanitizer/renderer and multi-theme editorial JPEG cover/card generator."""
from __future__ import annotations

import codecs
import html
import math
import os
import random
import re
import xml.etree.ElementTree as ET
from functools import lru_cache
from pathlib import Path
from string import Template
from tempfile import TemporaryDirectory

from PIL import Image, ImageColor, ImageDraw, ImageFont

from .themes import ALLOWED_CSS, DEFAULT_THEME, THEMES, Theme, get_theme

TEMPLATES = Path(__file__).resolve().parent / 'templates'
STYLES = THEMES[DEFAULT_THEME].styles


def _leaf(text: str, code: bool = False) -> str:
    if code:
        content = ''.join('&#160;' if ch == ' ' else f'&#{ord(ch)};' for ch in text.expandtabs(4))
    else:
        if re.search(r'[\u3400-\u9fff]', text):
            text = re.sub(
                r'(?<=[\u3400-\u9fff])[,;!?]',
                lambda m: m[0].translate(str.maketrans(',;!?', '，；！？')),
                text,
            )
            for straight, opening, closing in [('"', '“', '”'), ("'", '‘', '’')]:
                parts = text.split(straight)
                text = parts[0] + ''.join(
                    (opening if i % 2 == 0 else closing) + part for i, part in enumerate(parts[1:])
                )
        content = html.escape(text, quote=False)
    return f'<span leaf="">{content}</span>'


def _article(blocks: list[tuple[str, str]], title: str, theme: Theme) -> str:
    styles = theme.styles
    content: list[str] = []
    for kind, text in blocks:
        if kind not in {'heading', 'paragraph', 'quote', 'item', 'code', 'image'}:
            raise ValueError(f'Unknown content block kind: {kind}')
        if not text.strip() or (not content and kind == 'heading' and text.strip() == title.strip()):
            continue
        if kind == 'code':
            lines = ''.join(
                f'<p style="{styles["code-line"]}">{_leaf(line or " ", True)}</p>'
                for line in text.split('\n')
            )
            content.append(f'<section style="{styles[kind]}">{lines}</section>')
        else:
            tag = 'h3' if kind == 'heading' else 'p'
            value = '图注　' + text.strip() if kind == 'image' else text.strip()
            content.append(f'<{tag} style="{styles[kind]}">{_leaf(value)}</{tag}>')
    if not content:
        raise ValueError('WeChat article body is empty.')
    return f'<section style="{styles["root"]}">\n' + '\n'.join(content) + '\n</section>'


def validate_html(path: Path) -> None:
    """Validate UTF-8 BOM, strict XML/HTML whitelist, and inline CSS declarations."""
    raw = Path(path).read_bytes()
    if not raw.startswith(codecs.BOM_UTF8):
        raise ValueError('WeChat HTML must start with a UTF-8 BOM.')
    source = raw.decode('utf-8-sig')
    if '<!' in source or '<?' in source:
        raise ValueError('WeChat article body must be a bare <section> fragment.')
    try:
        root = ET.fromstring(source)
    except ET.ParseError as exc:
        raise ValueError('WeChat HTML contains unclosed or malformed tags.') from exc
    if root.tag != 'section' or not ''.join(root.itertext()).strip():
        raise ValueError('Root node must be a non-empty <section>.')
    for node in root.iter():
        if node.tag not in {'section', 'h3', 'p', 'span'}:
            raise ValueError(f'Disallowed HTML tag: <{node.tag}>')
        if node.tag == 'span':
            if node.attrib != {'leaf': ''} or len(node):
                raise ValueError('Text nodes must be leaf <span leaf=""> elements.')
        elif set(node.attrib) - {'style'} or (node.text or '').strip():
            raise ValueError('Disallowed attribute or unwrapped text outside <span leaf="">.')
        if (node.tail or '').strip():
            raise ValueError('Unwrapped trailing text found after child node.')
        for declaration in node.attrib.get('style', '').split(';'):
            if declaration and declaration.strip() not in ALLOWED_CSS:
                raise ValueError(f'Disallowed CSS declaration: {declaration.strip()}')


@lru_cache(maxsize=80)
def _font(size: int, body: bool = False) -> ImageFont.FreeTypeFont:
    env_key = 'SOCIAL_DRAFT_FONT_SANS' if body else 'SOCIAL_DRAFT_FONT_SERIF'
    env_font = os.environ.get(env_key)
    candidates: list[tuple[str, int]] = []
    if env_font:
        candidates.append((env_font, 0))
    if body:
        candidates.extend(
            [
                ('/System/Library/Fonts/STHeiti Light.ttc', 0),
                ('/System/Library/Fonts/PingFang.ttc', 0),
                ('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc', 2),
                ('/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc', 2),
                ('/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc', 0),
                ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 0),
            ]
        )
    else:
        candidates.extend(
            [
                ('/System/Library/Fonts/Supplemental/Songti.ttc', 6),
                ('/System/Library/Fonts/STHeiti Light.ttc', 0),
                ('/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc', 2),
                ('/usr/share/fonts/noto-cjk/NotoSerifCJK-Regular.ttc', 2),
                ('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc', 2),
                ('/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf', 0),
                ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 0),
            ]
        )
    for path, index in candidates:
        if Path(path).is_file():
            try:
                return ImageFont.truetype(path, size, index=index)
            except OSError:
                return ImageFont.truetype(path, size, index=0)
    raise ValueError(
        'No compatible CJK/serif font found. Install Noto CJK fonts or set '
        'SOCIAL_DRAFT_FONT_SERIF / SOCIAL_DRAFT_FONT_SANS.'
    )


def _draw_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    box: tuple[int, int, int, int],
    max_size: int,
    color: str | int,
    *,
    body: bool = False,
    center: bool = False,
) -> None:
    """Fit text inside a bounding box using actual rendered glyph bounds."""
    left, top, right, bottom = box
    width, height = right - left, bottom - top
    paragraphs = [part.strip() for part in text.splitlines() if part.strip()]
    if not paragraphs:
        raise ValueError('Cover or card text is empty.')
    for size in range(max_size, 27, -3):
        font = _font(size, body)
        rows: list[str] = []
        for paragraph in paragraphs:
            start = 0
            while start < len(paragraph):
                low, high = start, min(len(paragraph), start + width // max(1, size // 6) + 2)
                while low < high:
                    mid = (low + high + 1) // 2
                    if draw.textlength(paragraph[start:mid], font=font) <= width - 6:
                        low = mid
                    else:
                        high = mid - 1
                end = max(start + 1, low)
                if end < len(paragraph):
                    if paragraph[end] in '，。？！、：；）】》”’' or len(paragraph) - end == 1:
                        end = max(start + 1, end - 1)
                    elif paragraph[end].isascii() and paragraph[end].isalnum():
                        space = paragraph.rfind(' ', start + (end - start) // 2, end)
                        if space > start:
                            end = space
                rows.append(paragraph[start:end].strip())
                start = end
        row_boxes = [draw.textbbox((0, 0), line, font=font, anchor='lt') for line in rows]
        leading = int(size * (1.53 if body else 1.26))
        total = max(i * leading + b[3] for i, b in enumerate(row_boxes))
        if total > height or any(b[2] - b[0] > width for b in row_boxes):
            continue
        y = top + (height - total) // 2 if center else top
        for i, (line, bounds) in enumerate(zip(rows, row_boxes)):
            x = left + ((width - bounds[2] + bounds[0]) // 2 if center else 0)
            draw.text((x - bounds[0], y + i * leading), line, font=font, anchor='lt', fill=color)
        return
    raise ValueError('Text is too long to fit inside the card/cover box; split into shorter text.')


def _tint(a: str, b: str, weight: float) -> tuple[int, int, int]:
    r, g, bl = (round(x + (y - x) * weight) for x, y in zip(ImageColor.getrgb(a), ImageColor.getrgb(b)))
    return (r, g, bl)


def _artwork(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], phase: float, theme: Theme) -> None:
    """Procedural offline artwork tailored to each visual theme."""
    left, top, right, bottom = box
    width, height = right - left, bottom - top
    if theme.artwork == 'swiss':
        # Swiss grid bars + crisp vermilion accent rule
        draw.line((left + 74, top + 14, right - 74, top + 14), fill=theme.accent, width=5)
        cols = 6
        col_w = (width - 148) // cols
        for idx in range(cols):
            x0 = left + 74 + idx * col_w
            x1 = x0 + col_w - 14
            bar_h = int(height * (0.28 + 0.42 * abs(math.sin(phase + idx * 0.85))))
            fill = theme.accent if idx == int(phase * 2) % cols else _tint(theme.paper, theme.ink, 0.12 + 0.06 * (idx % 3))
            draw.rectangle((x0, bottom - bar_h - 46, x1, bottom - 46), fill=fill)
        return

    if theme.artwork == 'horizon':
        # Midnight luminous waveform contours
        for layer, weight in enumerate((0.16, 0.30, 0.55, 0.85)):
            def wave_y(x: int) -> int:
                t = (x - left) / width
                amp = 0.06 * math.sin(4.5 * t + phase + layer * 0.7) + 0.03 * math.cos(11 * t - layer)
                return round(top + height * (0.22 + 0.18 * layer + amp))

            pts = [(x, wave_y(x)) for x in range(left, right, 4)] + [(right, wave_y(right))]
            draw.polygon(pts + [(right, bottom), (left, bottom)], fill=_tint(theme.paper, '#1e293b', weight))
            draw.line(pts, fill=_tint(theme.paper, theme.accent, 0.25 + 0.18 * layer), width=2)
        return

    if theme.artwork == 'arch':
        # Warm editorial concentric arches strictly bounded inside the artwork box
        cx = left + int(width * (0.36 + 0.10 * math.sin(phase)))
        cy = bottom + int(height * 0.22)
        max_rad = max(40, int((cy - top) * 0.94))
        for idx, weight in enumerate((0.18, 0.34, 0.58, 0.85)):
            rad = int(max_rad * (1.0 - 0.19 * idx))
            draw.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=_tint(theme.paper, theme.accent, weight))
        return

    # Default 'ridge': layered ink mountain ridges with contour lines
    for layer, weight in enumerate((0.19, 0.36, 0.68, 1.0)):
        def ridge(x: int) -> int:
            t = (x - left) / width
            wave = (
                0.09 * math.sin(5.8 * t + phase + layer)
                + 0.044 * math.sin(15 * t - layer)
                + 0.014 * math.sin(38 * t + phase)
            )
            return round(top + height * (0.18 + 0.19 * layer + wave))

        edge = [(x, ridge(x)) for x in range(left, right, 4)] + [(right, ridge(right))]
        draw.polygon(edge + [(right, bottom), (left, bottom)], fill=_tint(theme.paper, theme.accent, weight))
        for offset in range(7, max(8, height // 7), 9):
            draw.line(
                [(x, min(y + offset, bottom)) for x, y in edge],
                fill=_tint(theme.paper, theme.accent, weight * 0.91),
                width=1,
            )


@lru_cache(maxsize=1)
def _grain() -> Image.Image:
    rng = random.Random(1701)
    tile = Image.new('L', (160, 160))
    tile.putdata([rng.randrange(65, 185) for _ in range(160 * 160)])
    return tile.convert('RGB')


def _save_jpeg(page: Image.Image, path: Path) -> None:
    grain = _grain()
    texture = Image.new('RGB', page.size)
    for y in range(0, page.height, grain.height):
        for x in range(0, page.width, grain.width):
            texture.paste(grain, (x, y))
    Image.blend(page, texture, 0.025).save(path, 'JPEG', quality=89, optimize=True, subsampling=0)


def _headline(
    draw: ImageDraw.ImageDraw,
    text: str,
    box: tuple[int, int, int, int],
    size: int,
    color: str,
    *,
    center: bool = False,
) -> None:
    phrases = [part for part in re.split(r'(?<=[，：；】])', text.strip()) if part]
    if len(phrases) == 2 and all(2 <= len(part) <= 18 for part in phrases):
        font = _font(size)
        longest = max(draw.textlength(part, font=font) for part in phrases)
        if longest > 0:
            size = min(size, max(40, int(size * (box[2] - box[0] - 12) / longest)))
        text = '\n'.join(phrases)
    _draw_text(draw, text, box, size, color, center=center)


def _cover(path: Path, text: str, wide: bool, theme: Theme) -> None:
    w, h = (2100, 900) if wide else (1080, 1080)
    page = Image.new('RGB', (w, h), theme.paper)
    draw = ImageDraw.Draw(page)
    if wide:
        _artwork(draw, (0, 510, w, h), 0.5, theme)
        _headline(draw, text, (95, 66, w - 95, 498), 128, theme.ink)
    else:
        draw.line((78, 80, w - 78, 80), fill=theme.accent, width=3)
        draw.line((78, h - 80, w - 78, h - 80), fill=theme.accent, width=3)
        _headline(draw, text, (90, 130, w - 90, h - 130), 146, theme.ink, center=True)
    _save_jpeg(page, path)


def _card(path: Path, text: str, index: int, count: int, theme: Theme) -> None:
    w, h = 1080, 1440
    page = Image.new('RGB', (w, h), theme.paper)
    draw = ImageDraw.Draw(page)
    margin = 74
    draw.line((margin, 110, w - margin, 110), fill=theme.accent, width=2)
    draw.text((w - margin, 80), f'{index:02d} / {count:02d}', anchor='rs', font=_font(32), fill=theme.accent)
    headline, _, body_text = text.strip().partition('\n')
    if body_text.strip():
        _headline(draw, headline, (margin, 170, w - margin, 438), 113, theme.ink)
        _draw_text(draw, body_text, (margin, 477, w - margin, 952), 76, theme.ink, body=True)
        _artwork(draw, (0, 980, w, h), index / 2, theme)
    else:
        _headline(draw, headline, (margin, 185, w - margin, 840), 152, theme.ink)
        _artwork(draw, (0, 840, w, h), index / 2, theme)
    _save_jpeg(page, path)


def render_package(
    root: Path,
    title: str,
    blocks: list[tuple[str, str]],
    card_texts: list[str],
    *,
    theme: str = DEFAULT_THEME,
) -> None:
    """Render WeChat HTML + preview + paired covers and 3:4 Xiaohongshu carousel cards."""
    if not title.strip() or not card_texts or any(not text.strip() for text in card_texts):
        raise ValueError('Title and non-empty card_texts are required.')
    selected = get_theme(theme)
    root = Path(root)
    article = _article(blocks, title, selected)
    root.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=root) as temp:
        stage = Path(temp)
        wechat, xhs = stage / 'wechat', stage / 'xhs'
        wechat.mkdir()
        xhs.mkdir()
        article_path = wechat / 'article.html'
        article_path.write_text(article, encoding='utf-8-sig')
        validate_html(article_path)
        preview = Template((TEMPLATES / 'wechat-preview.html').read_text('utf-8'))
        (wechat / 'preview.html').write_text(
            preview.substitute(title=html.escape(title), article=article),
            encoding='utf-8',
        )
        _cover(wechat / 'cover-wide.jpg', title, True, selected)
        _cover(wechat / 'cover-square.jpg', card_texts[0].strip().splitlines()[0], False, selected)
        for index, text in enumerate(card_texts, 1):
            _card(xhs / f'card-{index:02d}.jpg', text, index, len(card_texts), selected)
        card_names = {p.name for p in xhs.iterdir()}
        for folder in (wechat, xhs):
            destination = root / folder.name
            destination.mkdir(exist_ok=True)
            for file in folder.iterdir():
                file.replace(destination / file.name)
        for old in (root / 'xhs').glob('card-*.jpg'):
            if re.fullmatch(r'card-\d{2,}\.jpg', old.name) and old.name not in card_names:
                old.unlink()
