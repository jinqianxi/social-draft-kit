import tempfile
import unittest
from datetime import date
from pathlib import Path

from social_draft_kit.cli import main as cli_main
from social_draft_kit.risk_check import write_report


class RiskTests(unittest.TestCase):
    def report(self, surfaces):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'risk-check-report.md'
            write_report(path, surfaces, today=date(2026, 12, 13))
            return path.read_text(encoding='utf-8')

    @staticmethod
    def section(report, title):
        return report.split('## ' + title + '\n')[1].partition('\n## ')[0]

    def test_contacts_links_and_untrusted_labels_are_never_disclosed(self):
        mobile = '138' + '0000' + '1234'
        url = 'https://example.invalid/?share_uid=789123456'
        email = 'editor@example.invalid'
        report = self.report(
            {
                '小红书·卡片 2': '活动预告\n' + mobile + ' ' + url,
                '公众号·' + mobile: email,
            }
        )
        for private in (mobile, url, '789123456', email):
            self.assertNotIn(private, report)
        machine = self.section(report, '可能触发机器审核')
        self.assertIn('小红书·卡片 2 · 第 2 行', machine)
        self.assertIn('完整外链', machine)
        self.assertIn('可识别的联系方式', machine)
        self.assertIn('未命中', self.section(report, '内容本身与修改建议'))

    def test_html_scans_visible_text_and_link_destination_only(self):
        html_doc = (
            '<section><style>.x{color:blue}/* 全网最低价 */</style>'
            '<p><a href="https://example.invalid">资料</a></p></section>'
        )
        report = self.report({'公众号·正文': html_doc})
        self.assertIn('出现完整外链', report)
        self.assertNotIn('example.invalid', report)
        self.assertIn('未命中', self.section(report, '需确认的事实'))

    def test_sensitive_topics_and_subjective_superlatives(self):
        report = self.report(
            {
                '公众号·正文': '第一次在闲鱼找旧书。算命在民俗史中出现过。阿司匹林是这次阅读的主题。',
                '小红书·标题': '我最喜欢的第一排座位',
                '小红书·置顶评论': '对阅读笔记的排版感兴趣，可以在评论区留言。',
            }
        )
        self.assertIn('名单词', self.section(report, '可能触发机器审核'))
        self.assertIn('未命中', self.section(report, '内容本身与修改建议'))
        self.assertIn('未命中', self.section(report, '需确认的事实'))

    def test_warning_is_distinct_from_instruction(self):
        report = self.report(
            {
                '小红书·卡片 1': '请勿扫码进群。不要加微信报名。增加微生物的多样性。',
                '小红书·卡片 2': '欢迎加 V 报名。',
                '公众号·正文': '这款茶不能治愈糖尿病。\n这款食品可以根治糖尿病。',
            }
        )
        priority = self.section(report, '内容本身与修改建议')
        self.assertNotIn('卡片 1', priority)
        self.assertNotIn('公众号·正文 · 第 1 行', priority)
        self.assertIn('小红书·卡片 2', priority)
        self.assertIn('公众号·正文 · 第 2 行', priority)
        self.assertIn('治疗承诺', priority)

    def test_fee_paid_service_and_unsupported_ranking_are_distinct(self):
        report = self.report({'小红书·正文': '这次是收费占卜。书店自称全网销量第一。'})
        self.assertIn('付费占卜服务', self.section(report, '内容本身与修改建议'))
        self.assertIn('排名', self.section(report, '需确认的事实'))

    def test_source_history_propagates_to_undated_recruitment_copy(self):
        report = self.report(
            {
                '原稿·日期': '2024-12-04',
                '原稿·标题': '社区招募',
                '小红书·正文': '欢迎报名',
                '公众号·正文': '往期回顾。招募已经结束。',
            }
        )
        confirm = self.section(report, '需确认的事实')
        self.assertIn('历史招募时效', confirm)
        self.assertIn('小红书·正文', confirm)
        self.assertNotIn('公众号·正文', confirm)

    def test_source_filename_date_used_without_echoing_filename(self):
        report = self.report(
            {
                '原稿·2024-12-04-私人底稿.md': '青年社区招募',
                '小红书·备选标题': '翻开旧招募令',
                '公众号·双封面标题': '欢迎报名',
            }
        )
        confirm = self.section(report, '需确认的事实')
        self.assertIn('公众号·双封面标题', confirm)
        self.assertNotIn('小红书·备选标题', confirm)
        self.assertNotIn('私人底稿', report)

    def test_ordinary_historical_year_or_future_recruitment(self):
        report = self.report(
            {
                '原稿·正文': '2024年，书房里新添了一张木桌。',
                '小红书·正文': '2099-10-10 开放报名。',
            }
        )
        self.assertNotIn('历史招募时效', report)

    def test_unprovided_evidence_is_marked_for_human_review(self):
        report = self.report({'小红书·置顶评论': ''})
        self.assertIn('空字段', report)
        self.assertIn('人像授权', report)
        self.assertIn('主页简介', report)
        self.assertIn('平台最新准入', report)
        self.assertIn('未提供文字材料', self.report({}))

    def test_cli_risk_check_subcommand(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            draft = root / 'note.md'
            draft.write_text('# 测试\n\n欢迎加微信报名，全网最低价。\n', encoding='utf-8')
            report_path = root / 'out' / 'report.md'
            rc = cli_main(['risk-check', str(draft), '--platform', '小红书', '--out', str(report_path)])
            self.assertEqual(rc, 0)
            content = report_path.read_text(encoding='utf-8')
            self.assertIn('站外引流', content)
            self.assertIn('促销、排名或效果说法', content)

    def test_custom_rules_watchlist_and_negated_high_risk(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            rules = root / 'rules.json'
            rules.write_text(
                '{"watchlist_terms": ["内部测试版"], "high_risk_patterns": '
                '[{"pattern": "保证翻倍", "issue": "自定义收益承诺", "action": "删去保证措辞。"}]}',
                encoding='utf-8',
            )
            report_path = root / 'report.md'
            write_report(
                report_path,
                {
                    '公众号·正文': '这是内部测试版说明。\n请勿轻信保证翻倍的说法。\n本产品保证翻倍。',
                },
                today=date(2026, 12, 13),
                custom_rules_path=rules,
            )
            content = report_path.read_text(encoding='utf-8')
            self.assertIn('自定义观察词库条目', self.section(content, '可能触发机器审核'))
            priority = self.section(content, '内容本身与修改建议')
            self.assertNotIn('第 2 行', priority)
            self.assertIn('第 3 行', priority)
            self.assertIn('自定义收益承诺', priority)


if __name__ == '__main__':
    unittest.main()
