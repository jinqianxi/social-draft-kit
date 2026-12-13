import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from social_draft_kit.images import extract_local_images, optimize_local_images
from social_draft_kit.pipeline import build_and_verify


class ImageOptimizerTests(unittest.TestCase):
    def test_extracts_local_images_and_skips_remote_urls(self):
        md = '![远程](https://example.com/a.jpg)\n![本地](photos/desk.png)\n![内联](data:image/png;base64,abc)\n'
        self.assertEqual(extract_local_images(md), [('本地', 'photos/desk.png')])

    def test_resizes_strips_exif_and_validates_in_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            src_dir = root / 'article'
            (src_dir / 'photos').mkdir(parents=True)

            # Create an oversized RGBA PNG + a JPEG carrying EXIF metadata
            png_path = src_dir / 'photos/wide.png'
            Image.new('RGBA', (2400, 1200), (46, 107, 79, 200)).save(png_path, 'PNG')

            jpg_path = src_dir / 'photos/camera.jpg'
            img = Image.new('RGB', (1000, 800), '#f5f1e8')
            exif = img.getexif()
            exif[0x010F] = 'TestCameraMaker'
            img.save(jpg_path, 'JPEG', exif=exif)

            md_path = src_dir / 'post.md'
            md_path.write_text(
                '# 配图测试\n\n正文段落足够长用来当摘要。\n\n'
                '![宽图](photos/wide.png)\n\n![相机图](photos/camera.jpg)\n\n![不存在的占位图](photos/missing.jpg)\n',
                encoding='utf-8',
            )

            target, wx_msg, _ = build_and_verify(md_path, root / 'out', 'img-demo', theme='editorial')
            self.assertIn('passed', wx_msg)
            manifest = json.loads((target / 'wechat-draft-manifest.json').read_text(encoding='utf-8'))
            assets = manifest['assets']
            self.assertEqual(len(assets), 2)

            first = target / assets[0]['output']
            with Image.open(first) as out1:
                self.assertEqual(out1.format, 'JPEG')
                self.assertEqual(out1.size, (1440, 720))

            second = target / assets[1]['output']
            with Image.open(second) as out2:
                self.assertEqual(out2.format, 'JPEG')
                self.assertEqual(len(out2.getexif()), 0)

    def test_rejects_path_traversal_and_absolute_paths(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            outside = root / 'secret.jpg'
            Image.new('RGB', (400, 400), '#ffffff').save(outside, 'JPEG')
            article_dir = root / 'article'
            article_dir.mkdir()

            md_escape = article_dir / 'escape.md'
            md_escape.write_text('![越界](../secret.jpg)\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'escapes'):
                optimize_local_images([md_escape], root / 'assets')

            md_abs = article_dir / 'abs.md'
            md_abs.write_text(f'![绝对]({outside})\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'relative'):
                optimize_local_images([md_abs], root / 'assets')


if __name__ == '__main__':
    unittest.main()
