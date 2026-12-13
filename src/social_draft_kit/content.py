"""Read local Markdown or plain-text editorial material and prepare dual-platform copy."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

SOURCE_TYPES = {'.md', '.markdown', '.txt'}
PRIVATE_DIRS = {'.credentials', 'credentials', 'secrets', 'node_modules', 'output', '__pycache__'}


def source_files(source: Path) -> list[Path]:
    source = Path(source)
    if source.is_symlink():
        raise ValueError('Please pass the source file or directory directly; symlinks are skipped.')
    if source.is_file() and source.suffix.lower() in SOURCE_TYPES:
        return [source]
    if not source.is_dir():
        raise ValueError('Source must be a Markdown/TXT file or a directory containing them.')
    files: list[Path] = []
    for path in source.rglob('*'):
        if (
            path.suffix.lower() in SOURCE_TYPES
            and not path.is_symlink()
            and path.is_file()
            and not any(
                part.startswith('.') or part.lower() in PRIVATE_DIRS
                for part in path.relative_to(source).parts
            )
        ):
            files.append(path)
    if not files:
        raise ValueError('No Markdown or TXT files found in the source directory.')

    def priority(path: Path) -> tuple[int, str]:
        return (0 if re.search(r'正文|底稿|定稿|信息卡|^article$|^index$', path.stem, re.I) else 1, path.as_posix())

    return sorted(files, key=priority)


def plain(text: str) -> str:
    text = re.sub(r'!?\[([^\]]*)\]\([^)]*\)', r'\1', text)
    text = re.sub(r'(\*\*|__|~~|`)(.*?)\1', r'\2', text)
    return text.strip()


def parse_file(path: Path) -> tuple[dict[str, str], str, list[tuple[str, str]], str]:
    path = Path(path)
    raw = path.read_text(encoding='utf-8-sig').replace('\r\n', '\n')
    metadata: dict[str, str] = {}
    lines = raw.splitlines()
    if lines and lines[0].strip() == '---' and '---' in lines[1:]:
        end = lines.index('---', 1)
        for line in lines[1:end]:
            key, _, value = line.partition(':')
            if key.strip() in {'title', 'author', 'date'}:
                metadata[key.strip()] = value.strip().strip('"\'')
        lines = lines[end + 1:]

    blocks: list[tuple[str, str]] = []
    paragraph: list[str] = []
    code: list[str] = []
    fence: str | None = None
    first_title = ''

    def flush() -> None:
        if paragraph:
            blocks.append(('paragraph', plain(' '.join(paragraph))))
            paragraph.clear()

    for line in lines:
        s = line.strip()
        marker = re.match(r'^(`{3,}|~{3,})', s)
        if fence:
            if marker and marker[1][0] == fence[0] and len(marker[1]) >= len(fence):
                blocks.append(('code', '\n'.join(code)))
                code.clear()
                fence = None
            else:
                code.append(line)
        elif marker:
            flush()
            fence = marker[1]
        elif not s or re.fullmatch(r'([-*_])\1{2,}', s):
            flush()
        elif re.match(r'^#{1,6}\s', s):
            flush()
            heading = plain(s.lstrip('# '))
            if s.startswith('# ') and not first_title and not blocks:
                first_title = heading
            else:
                blocks.append(('heading', heading))
        elif s.startswith('>') or re.match(r'^(?:[-+*]|\d+[.)])\s+', s):
            flush()
            kind = 'quote' if s.startswith('>') else 'item'
            content = plain(re.sub(r'^(?:>\s*|(?:[-+*]|\d+[.)])\s+)', '', s))
            blocks.append((kind, content))
        elif re.fullmatch(r'!\[[^\]]*\]\([^)]*\)', s):
            flush()
            caption = plain(s)
            if caption:
                blocks.append(('image', caption))
        else:
            paragraph.append(s)

    flush()
    if code:
        blocks.append(('code', '\n'.join(code)))

    title = metadata.get('title') or first_title or path.stem
    return metadata, title, [(k, t) for k, t in blocks if t], raw


def short(text: str, size: int) -> str:
    if len(text) <= size:
        return text
    prefix = text[: size - 1]
    breaks = list(re.finditer(r'[，、。！？，：；\s]', prefix))
    if breaks and breaks[-1].start() >= size // 2:
        return prefix[: breaks[-1].start()]
    return prefix + '…'


def prepare_copy(
    title: str,
    blocks: list[tuple[str, str]],
    copy_path: Path | None,
    source_paths: list[Path],
) -> dict[str, object]:
    if copy_path:
        data = json.loads(Path(copy_path).read_text(encoding='utf-8-sig'))
        digest = data.get('source_sha256')
        if digest and (
            len(source_paths) != 1
            or hashlib.sha256(Path(source_paths[0]).read_bytes()).hexdigest() != digest
        ):
            raise ValueError('Reviewed copy source_sha256 does not match the current source file.')
        return {k: data[k] for k in ('title_candidates', 'body', 'tags', 'card_texts')}

    sentences: list[str] = []
    headings: list[str] = []
    for kind, text in blocks:
        if kind == 'heading':
            headings.append(text)
        elif kind in {'paragraph', 'quote', 'item'}:
            for part in re.split(r'(?<=[。！？.!?])\s*', text):
                part = re.sub(r'^(?:综上所述|值得一提的是|毋庸置疑)[，,：:]?\s*', '', part.strip())
                if part and part not in sentences:
                    sentences.append(part)
    if not sentences:
        sentences = headings or [text for _, text in blocks] or [title]

    count = min(len(sentences), 7)
    selected = [sentences[i * (len(sentences) - 1) // max(1, count - 1)] for i in range(count)]
    body = '\n\n'.join(short(s, max(90, 820 // count)) for s in selected)
    base = title.strip('【】《》 ')
    candidates = [
        short(base, 18),
        short(base, 13) + '，聊两句',
        '关于' + short(base, 12) + '的笔记',
    ]
    words = re.findall(r'[\u3400-\u9fff]{2,8}|[A-Za-z0-9]{2,12}', base)
    tags = list(dict.fromkeys((words[:1] or []) + ['日常记录', '阅读笔记']))
    cards = list(dict.fromkeys([candidates[0]] + [short(s, 76) for s in selected[:5]]))
    extras = [short(h, 72) for h in headings] + [
        '读到这里\n你最想留下哪个细节？',
        '接着聊聊\n读这段话时，你想起了什么？',
        '留个问题\n如果能问作者一句，你会问什么？',
    ]
    for extra in extras:
        if len(cards) >= 4:
            break
        if extra not in cards:
            cards.append(extra)
    return dict(title_candidates=candidates, body=body, tags=tags, card_texts=cards)
