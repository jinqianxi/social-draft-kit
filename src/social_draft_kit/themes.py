"""Built-in visual and typography themes for offline WeChat & Xiaohongshu rendering."""
from __future__ import annotations

from dataclasses import dataclass

SERIF = "font-family:'Songti SC',Georgia,serif"


@dataclass(frozen=True)
class Theme:
    name: str
    label: str
    description: str
    paper: str
    ink: str
    accent: str
    artwork: str
    styles: dict[str, str]


def _make_styles(
    *,
    accent: str,
    heading_color: str,
    body_color: str,
    quote_border: str,
    item_border: str,
    code_bg: str,
    code_border: str,
) -> dict[str, str]:
    return {
        'root': (
            f'max-width:677px;margin:0 auto;padding:0 16px;background:#FFFFFF;color:{body_color};'
            'line-height:1.9;letter-spacing:0.3px;word-break:break-word'
        ),
        'heading': f'{SERIF};font-size:22px;font-weight:700;color:{heading_color};margin:40px 0 16px;line-height:1.4',
        'paragraph': 'font-size:15px;margin:0 0 22px',
        'quote': (
            f'{SERIF};font-size:19px;color:{heading_color};margin:28px 0;padding:18px 12px;'
            f'border-top:1px solid {quote_border};border-bottom:1px solid {quote_border};line-height:1.85'
        ),
        'item': f'font-size:15px;margin:0 0 10px;padding:0 0 0 12px;border-left:2px solid {item_border}',
        'image': f'font-size:13px;color:{body_color};text-align:center;margin:0 0 24px',
        'code': f'margin:0 0 20px;padding:11px 14px;background:{code_bg};border-left:3px solid {code_border}',
        'code-line': f'margin:0;font-family:Consolas,monospace;font-size:13px;line-height:1.6;color:{accent}',
    }


THEMES: dict[str, Theme] = {
    'forest': Theme(
        name='forest',
        label='Forest Ink (森墨山水)',
        description='Warm rice paper with deep forest ink and procedural contour ridges.',
        paper='#f5f1e8',
        ink='#1a2e1f',
        accent='#2e6b4f',
        artwork='ridge',
        styles=_make_styles(
            accent='#24292F',
            heading_color='#2B2B2B',
            body_color='#525252',
            quote_border='#E8E8E8',
            item_border='#B5C8BC',
            code_bg='#F6F8FA',
            code_border='#4A5D52',
        ),
    ),
    'editorial': Theme(
        name='editorial',
        label='Swiss Editorial (瑞士杂志)',
        description='Crisp gallery white with carbon ink, vermilion rules, and Swiss grid geometry.',
        paper='#fbfbfa',
        ink='#141414',
        accent='#c83e2b',
        artwork='swiss',
        styles=_make_styles(
            accent='#1F2328',
            heading_color='#141414',
            body_color='#3F3F46',
            quote_border='#E4E4E7',
            item_border='#C83E2B',
            code_bg='#F8F8F8',
            code_border='#C83E2B',
        ),
    ),
    'midnight': Theme(
        name='midnight',
        label='Midnight Studio (午夜极客)',
        description='Deep slate canvas with alabaster typography and warm amber accent lines.',
        paper='#121826',
        ink='#f4f1ea',
        accent='#e0a458',
        artwork='horizon',
        styles=_make_styles(
            accent='#1E293B',
            heading_color='#0F172A',
            body_color='#334155',
            quote_border='#CBD5E1',
            item_border='#D97706',
            code_bg='#F1F5F9',
            code_border='#1E293B',
        ),
    ),
    'warm-sand': Theme(
        name='warm-sand',
        label='Warm Sand (暖沙手账)',
        description='Soft apricot sand paper with espresso ink and subtle terracotta arcs.',
        paper='#f7efe5',
        ink='#3b271c',
        accent='#b4653f',
        artwork='arch',
        styles=_make_styles(
            accent='#3B271C',
            heading_color='#3B271C',
            body_color='#5C473B',
            quote_border='#E6D5C3',
            item_border='#C48765',
            code_bg='#FAF4EC',
            code_border='#B4653F',
        ),
    ),
}

DEFAULT_THEME = 'forest'

ALLOWED_CSS: set[str] = {
    declaration
    for theme in THEMES.values()
    for style in theme.styles.values()
    for declaration in style.split(';')
}


def get_theme(name: str | None = None) -> Theme:
    key = (name or DEFAULT_THEME).strip().lower()
    if key not in THEMES:
        available = ', '.join(sorted(THEMES))
        raise ValueError(f'Unknown theme "{name}". Available themes: {available}')
    return THEMES[key]
