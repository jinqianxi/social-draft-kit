"""Offline editorial risk preflight for WeChat Official Account and Xiaohongshu drafts.

No URLs are fetched and no private contact strings or filenames are echoed into the report.
Supports optional user-supplied JSON rules for custom terms and compliance checks.
"""
from __future__ import annotations

import json
import re
import unicodedata
from datetime import date
from html.parser import HTMLParser
from pathlib import Path


class _VisibleText(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self.hidden = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in ('style', 'script'):
            self.hidden += 1
        if self.hidden:
            return
        if tag in ('br', 'p', 'section', 'div', 'li', 'h1', 'h2', 'h3'):
            self.parts.append('\n')
        if tag == 'a':
            self.parts.append(' ' + (dict(attrs).get('href') or '') + ' ')

    def handle_endtag(self, tag: str) -> None:
        if tag in ('style', 'script') and self.hidden:
            self.hidden -= 1

    def handle_data(self, data: str) -> None:
        if not self.hidden:
            self.parts.append(data)


def _text(value: str) -> str:
    if re.search(r'<(?:section|html|div|p|a|span|h[1-6])\b', value, re.I):
        parser = _VisibleText()
        parser.feed(value)
        parser.close()
        value = ''.join(parser.parts)
    return unicodedata.normalize('NFKC', value)


_LABEL = re.compile(
    r'(原稿|底稿|来源|公众号|微信|小红书)·'
    r'(正文|标题(?:候选)?|候选标题|备选标题|摘要|标签|话题|双封面标题|封面|卡片|轮播卡片|评论|置顶评论|导语|来源日期|日期|文件名|素材信息|元数据)'
    r'(?: *([1-9]\d?))?'
)
_CONTACT = re.compile(
    r'(?<!\d)(?:\+?86[ -]?)?1[3-9]\d(?:[ -]?\d){8}(?!\d)'
    r'|[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}'
    r'|(?<!\d)0\d{2,3}[- ]?\d{7,8}(?!\d)'
    r'|(?:微信号|微信|QQ|微[信讯]号|V信|VX)\s*[:：]\s*[A-Za-z0-9_-]{4,}',
    re.I,
)
_URL = re.compile(r'(?:https?://|www\.)[^\s<>）)]+', re.I)
_INVITE = re.compile(r'招募|报名|招租|招人|招新|应聘|招聘')
_ARCHIVE = re.compile(
    r'已(?:经)?(?:结束|截止|过期|停止)|不再(?:招募|接受报名)|仅(?:作|供)(?:回顾|存档)'
    r'|历史(?:回顾|存档)|往期回顾|旧招募令|旧稿|当年的|翻到.{0,30}招募令|20\d{2}\s*年的招募令'
)
_CURRENT = re.compile(
    r'(?:欢迎|马上|现在|开始|立即|赶快|正在|继续|重新|开放).{0,5}(?:报名|招募|加入|应聘)'
    r'|报名(?:入口|方式|链接)|招募中'
)
_DATE = re.compile(r'(?<!\d)(20\d{2})(?:年|[-/.])(\d{1,2})(?:月|[-/.])(\d{1,2})(?!\d)')
_YEAR = re.compile(r'(?<!\d)(20\d{2})年')
_REDIRECT = re.compile(
    r'(?:(?<!增)加(?:我)?\s*(?:微信|微(?=\s|$)|VX|V(?:信)?(?![A-Za-z]))'
    r'|扫码(?:添加|进群|报名|支付)|私信(?:我)?领(?:取)?'
    r'|(?:微信|站外)(?:转账|付款|下单)|(?:去|到)(?:淘宝|闲鱼|拼多多)(?:下单|购买))',
    re.I,
)
_LIST = re.compile(r'闲鱼|淘宝|拼多多|算命|测卦|塔罗|改运|看风水|招财|博彩|耽美|阿司匹林|布洛芬|搞钱')
_HIGH = (
    (
        r'(?:本品|这款茶|这款食品|保健品|精油|这款产品).{0,12}(?:能|可|保证|一定)?(?:治愈|根治|治疗)(?:高血压|糖尿病|癌症|抑郁症|疾病)',
        '普通商品宣称治疗疾病',
        '删除治疗承诺，仅保留可核实的成分或体验。',
    ),
    (
        r'(?:理财|投资|本项目|投资产品).{0,12}(?:保证收益|稳赚不赔|保本保收益)',
        '向投资者承诺确定回报',
        '删除收益保证，核实业务资质和实际风险。',
    ),
    (
        r'(?:收费(?:算命|改运|占卜)|付费(?:改运|占卜)|(?:算命|占卜).{0,5}(?:每次|收费)\s*\d+)',
        '招揽付费占卜服务',
        '移除收费招揽和交易入口；文化介绍可保留。',
    ),
    (
        r'(?:应聘|报名入职|入职前).{0,10}(?:先交|先付|必须缴纳).{0,6}(?:押金|保证金)',
        '招募要求预付押金',
        '核实费用和收款主体，删除预付押金的招募引导。',
    ),
    (
        r'(?:课程|培训|考证).{0,8}(?:保证通过|包过|保证就业)',
        '培训服务承诺确定结果',
        '删除保证性措辞，写明可核实的课程内容与服务条件。',
    ),
)
_CLAIM = re.compile(r'全网(?:销量第一|最低价)|全国(?:唯一|销量第一)|限时优惠|永久有效|100%\s*有效')
_REPORTED = re.compile(
    r'(?:请勿|不要|切勿|不能|禁止|避免|拒绝|并非|不(?:能|可|会|要|用|得|必)?|无需|没有|不得声称|警惕|反对|辟谣|骗局|谣言|虚假宣传|错误示例|诈骗话术)'
)


def load_custom_rules(
    rules_path: Path | None,
) -> tuple[re.Pattern[str] | None, list[tuple[re.Pattern[str], str, str]]]:
    """Load optional JSON custom watchlist terms and high-risk patterns."""
    if rules_path is None:
        return None, []
    data = json.loads(Path(rules_path).read_text(encoding='utf-8-sig'))
    if not isinstance(data, dict):
        raise ValueError('Custom rules file must contain a JSON object.')

    watchlist_pattern: re.Pattern[str] | None = None
    terms = data.get('watchlist_terms', [])
    if terms:
        if not isinstance(terms, list) or not all(isinstance(t, str) and t.strip() for t in terms):
            raise ValueError('watchlist_terms must be a list of non-empty strings.')
        watchlist_pattern = re.compile('|'.join(re.escape(t.strip()) for t in terms), re.I)

    high_rules: list[tuple[re.Pattern[str], str, str]] = []
    raw_high = data.get('high_risk_patterns', [])
    if raw_high:
        if not isinstance(raw_high, list):
            raise ValueError('high_risk_patterns must be a list of objects.')
        for item in raw_high:
            if not isinstance(item, dict) or not all(
                isinstance(item.get(k), str) and item[k].strip() for k in ('pattern', 'issue', 'action')
            ):
                raise ValueError('Each high_risk_patterns entry must define non-empty pattern, issue, and action.')
            try:
                compiled = re.compile(item['pattern'])
            except re.error as exc:
                raise ValueError(f'Invalid regex in custom rules: {exc}') from exc
            high_rules.append((compiled, item['issue'].strip(), item['action'].strip()))
    return watchlist_pattern, high_rules


def _affirmed(clause: str, pattern: str | re.Pattern[str]) -> bool:
    """Keep warning or negated wording from triggering a false positive."""
    for hit in re.finditer(pattern, clause):
        lead = re.split(r'但是|然而|其实|但', clause[: hit.start()])[-1]
        proposition = (lead + hit.group()).replace('稳赚不赔', '稳赚').replace('不但', '')
        if not _REPORTED.search(proposition) and not re.search(
            r'是(?:骗术|骗局|谣言|错误的)|并不可信', clause[hit.end() : hit.end() + 12]
        ):
            return True
    return False


def _older(text: str, today: date) -> bool:
    for hit in _DATE.finditer(text):
        try:
            if date(*map(int, hit.groups())) < today:
                return True
        except ValueError:
            continue
    return any(int(year) < today.year for year in _YEAR.findall(text))


def write_report(
    path: Path,
    surfaces: dict[str, str],
    *,
    today: date | None = None,
    custom_rules_path: Path | None = None,
) -> None:
    """Write a structured Markdown risk preflight report to path."""
    path = Path(path)
    custom_watchlist, custom_high = load_custom_rules(custom_rules_path)
    prepared: list[tuple[str, str, str]] = []
    for index, (key, value) in enumerate(surfaces.items(), 1):
        match = _LABEL.fullmatch(key)
        platform = key.partition('·')[0]
        label = (
            key
            if match
            else (platform if platform in ('原稿', '底稿', '来源', '公众号', '微信', '小红书') else '材料')
            + f'·字段 {index}'
        )
        prepared.append((platform, label, _text(value)))

    source_names = {'原稿', '底稿', '来源'}
    source = '\n'.join(text for platform, _, text in prepared if platform in source_names)
    today = today or date.today()
    old_filename = any(_older(key, today) for key in surfaces if key.partition('·')[0] in source_names)
    old_source = bool(_INVITE.search(source) and (old_filename or _older(source, today)))

    machine: list[str] = []
    priority: list[str] = []
    confirm: list[str] = []

    for platform, label, text in prepared:
        archived = bool(_ARCHIVE.search(text))
        historical = old_source or (_INVITE.search(text) and _older(text, today))
        for lineno, raw_line in enumerate(text.splitlines(), 1):
            line = raw_line.strip()
            if not line:
                continue
            where = f'**{label} · 第 {lineno} 行**'

            def add(group: list[str], issue: str, action: str) -> None:
                group.append(f'- {where}　{issue}。{action}')

            if _CONTACT.search(line):
                add(machine, '出现可识别的联系方式', '核实用途与公开授权；非必要信息删去，必要联系改用平台允许的入口。')
            elif re.search(r'(?<!\d)\d{8,}(?!\d)', line):
                add(machine, '连续长数字可能被识别成账号或联系方式', '核对数字用途；有明确含义的编号可保留并注明。')
            if _URL.search(line):
                add(machine, '出现完整外链，去向未检查', '小红书稿建议移除外链改为站内可读信息；公众号核实落地页与当前入口规则。')
            if '二维码' in line:
                add(machine, '文字提及二维码', '人工查看成图及去向；仅有这几个字无法判断用途。')
            if _REDIRECT.search(line):
                add(machine, '词面包含站外联系或私信领取动作', '核对句意；风险提醒可以保留。')
            if _LIST.search(line):
                add(machine, '可能命中品牌、受限主题或药品等名单词', '结合上下文复核；正常讨论和个人表达可保留。')
            if custom_watchlist and custom_watchlist.search(line):
                add(machine, '命中自定义观察词库条目', '按团队自定义发布规范复核上下文后决定保留或改写。')
            if (
                _INVITE.search(line)
                and re.search(r'薪资|待遇|月薪|租金|费用|元/月', line)
                and (_CONTACT.search(line) or _CURRENT.search(line))
            ):
                add(machine, '招募、待遇与行动入口共同出现，可能被识别为广告', '核实主体和适用的招募入口。')

            clauses = re.split(r'[。！？!?；;，,]', line)
            for pattern, issue, action in _HIGH:
                if any(_affirmed(clause, pattern) for clause in clauses):
                    add(priority, issue, action)
            for pattern, issue, action in custom_high:
                if any(_affirmed(clause, pattern) for clause in clauses):
                    add(priority, issue, action)
            if platform == '小红书' and any(_affirmed(clause, _REDIRECT) for clause in clauses):
                add(priority, '包含小红书平台易触发限流的站外引流、交易或私信领取引导', '删除该引导，可保留站内评论交流。')
            if any(_affirmed(clause, _CLAIM) for clause in clauses):
                add(confirm, '促销、排名或效果说法需要证据', '核对比较范围、来源、时间与适用条件；缺少依据时删除该项。')
            if historical and _INVITE.search(line) and (not archived or _CURRENT.search(line)):
                add(confirm, '历史招募时效待确认', '向主办方核实本期日期、名额与入口；仅作回顾时标明原期次并删除即时邀约。')

    def section(title: str, rows: list[str], empty: str) -> list[str]:
        return [f'## {title}', '', *(rows or [empty]), '']

    lines = [
        '# 双平台草稿风控前检',
        '',
        '位置按传入字段和可读文本行标注。原稿命中用于追溯，分别查看成稿字段可确认是否带入。',
        '',
        '## 检查材料',
        '',
    ]
    lines.extend(f'- {label}（{"已检查文字" if text.strip() else "空字段"}）' for _, label, text in prepared)
    if not prepared:
        lines.append('未提供文字材料。')
    lines += [''] + section('可能触发机器审核', machine, '所给文本未命中已实现的机器召回规则。')
    lines += section('内容本身与修改建议', priority, '所给文本未命中已实现的实质问题规则。')
    lines += section('需确认的事实', confirm, '所给文本未命中已实现的事实核验规则。')
    lines += [
        '## 人工复核边界',
        '',
        '- 逐张查看封面、轮播成图与现场照片，核实正面人像授权、背景隐私、标识、二维码及真实去向。卡片文案仅覆盖传入的文字。',
        '- 对照原始资料或时间戳记录，核实人名、称号、引语归属、人数、地点与日期，并比对双平台成稿。',
        '- 核实招募主体、商业利益、授权与本期活动期限。检查主页简介、评论区与站内承接方式是否一致。',
        '- 离线规则仅覆盖列出的文本模式；视听素材、平台最新准入与后台审核信号仍需人工核查。',
        '',
    ]
    path.write_text('\n'.join(lines), encoding='utf-8')
