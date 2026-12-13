import json
import tempfile
import unittest
from pathlib import Path

from social_draft_kit.cli import main as cli_main
from social_draft_kit.content import parse_file, prepare_copy, source_files
from social_draft_kit.pipeline import generate
from social_draft_kit.wechat_draft import check_wechat_manifest
from social_draft_kit.xhs_draft import check_xhs_manifest


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.material = self.root / 'notes'
        self.material.mkdir()
        self.source = self.material / '活动信息卡.md'
        self.source.write_text(
            '---\ntitle: 社区书房里的读书会\nauthor: 开源编辑部\n---\n'
            '# 社区书房里的读书会\n\n## 一本书\n\n'
            '周日下午，大家带了各自正在读的书，在窗边聊了两小时。\n\n'
            '> 下次想读什么？\n',
            encoding='utf-8',
        )

    def test_markdown_and_directory_entry_points(self):
        extra = self.material / '校对转写.txt'
        extra.write_text('聊到最后，话题又回到了为什么好工具喜欢做减法。', encoding='utf-8')
        self.assertEqual(source_files(self.material), [self.source, extra])

        rc = cli_main(['build', str(self.material), '--output', str(self.root / 'output'), '--slug', 'read'])
        self.assertEqual(rc, 0)

        output = self.root / 'output/read'
        wxfile = output / 'wechat-draft-manifest.json'
        xhsfile = output / 'xhs-draft-manifest.json'
        wx = json.loads(wxfile.read_text(encoding='utf-8'))
        self.assertEqual(wx['author'], '开源编辑部')
        self.assertIn('做减法', (output / wx['body_html']).read_text(encoding='utf-8-sig'))
        self.assertIn('passed', check_wechat_manifest(wxfile))
        self.assertIn('passed', check_xhs_manifest(xhsfile))

        xhs = json.loads(xhsfile.read_text(encoding='utf-8'))
        self.assertGreaterEqual(len(xhs['images']), 4)
        self.assertEqual(len(xhs['images']), len(xhs['card_texts']))
        self.assertTrue((output / 'risk-check-report.md').stat().st_size > 0)

        # Idempotent rebuild with identical source succeeds; manual edits are protected.
        self.assertEqual(generate(self.material, output.parent, 'read'), output)
        (output / 'xhs/copy.md').write_text('人工终稿', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'already exists'):
            generate(self.material, output.parent, 'read')
        self.assertEqual((output / 'xhs/copy.md').read_text(encoding='utf-8'), '人工终稿')
        self.assertFalse(list(output.parent.glob('.draft-*')))

        # Manifest validation catches dimension mismatch and path traversal.
        wx['cover_wide'] = wx['cover_square']
        wxfile.write_text(json.dumps(wx), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, '2100x900'):
            check_wechat_manifest(wxfile)

        wx['cover_wide'] = '../outside.jpg'
        (output.parent / 'outside.jpg').touch()
        wxfile.write_text(json.dumps(wx), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'escapes'):
            check_wechat_manifest(wxfile)

    def test_copy_guard_and_paths(self):
        _, title, blocks, _ = parse_file(self.source)
        data = prepare_copy(title, blocks, None, [self.source])
        self.assertEqual(len(data['title_candidates']), 3)

        bad_copy = self.root / 'reviewed.json'
        bad_copy.write_text(
            json.dumps(
                {
                    'source_sha256': '0' * 64,
                    'title_candidates': ['t'],
                    'body': 'b',
                    'tags': ['tag'],
                    'card_texts': ['1', '2', '3', '4'],
                }
            ),
            encoding='utf-8',
        )
        with self.assertRaisesRegex(ValueError, 'source_sha256'):
            prepare_copy(title, blocks, bad_copy, [self.source])

        with self.assertRaisesRegex(ValueError, 'Slug'):
            generate(self.source, self.root / 'output', '../other')

        empty = self.root / 'only-photos'
        empty.mkdir()
        with self.assertRaisesRegex(ValueError, 'No Markdown'):
            source_files(empty)


if __name__ == '__main__':
    unittest.main()
