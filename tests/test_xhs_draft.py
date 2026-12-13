import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from social_draft_kit.xhs_draft import check_xhs_manifest


class XhsDraftTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / 'xhs').mkdir()
        img = self.root / 'xhs/card-01.jpg'
        Image.new('RGB', (1080, 1440), '#f5f1e8').save(img, 'JPEG')
        self.manifest = self.root / 'xhs-draft-manifest.json'
        self.valid = {
            'action': 'save_draft',
            'account': '',
            'title': '周末读书会笔记',
            'body': '周日下午，大家带着各自正在读的书聊了两小时。',
            'tags': ['阅读笔记', '日常记录'],
            'images': ['xhs/card-01.jpg'],
        }

    def write(self, data):
        self.manifest.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')

    def test_valid_manifest_passes(self):
        self.write(self.valid)
        self.assertIn('passed', check_xhs_manifest(self.manifest))

    def test_rejects_wrong_action_and_long_title(self):
        bad_action = dict(self.valid, action='publish_now')
        self.write(bad_action)
        with self.assertRaisesRegex(ValueError, 'save_draft'):
            check_xhs_manifest(self.manifest)

        long_title = dict(self.valid, title='超' * 21)
        self.write(long_title)
        with self.assertRaisesRegex(ValueError, 'title'):
            check_xhs_manifest(self.manifest)

    def test_rejects_path_traversal_and_tiny_image(self):
        outside = self.root.parent / 'outside.jpg'
        Image.new('RGB', (1080, 1440), '#ffffff').save(outside, 'JPEG')
        self.addCleanup(lambda: outside.exists() and outside.unlink())
        self.write(dict(self.valid, images=['../outside.jpg']))
        with self.assertRaisesRegex(ValueError, 'escapes'):
            check_xhs_manifest(self.manifest)

        tiny = self.root / 'xhs/tiny.jpg'
        Image.new('RGB', (100, 100), '#ffffff').save(tiny, 'JPEG')
        self.write(dict(self.valid, images=['xhs/tiny.jpg']))
        with self.assertRaisesRegex(ValueError, 'too small'):
            check_xhs_manifest(self.manifest)


if __name__ == '__main__':
    unittest.main()
