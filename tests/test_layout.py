import codecs
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageColor, ImageDraw

from social_draft_kit import layout
from social_draft_kit.themes import THEMES


class LayoutTests(unittest.TestCase):
    def test_render_magazine_pack(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            title = '【周末笔记】开源书房为什么坚持做减法'
            cards = [
                '周末笔记：为什么好工具喜欢做减法',
                '先拦截风险\n把容易出错的排版细节挡在离线阶段。',
                '双平台一致\n公众号封面与小红书 3:4 卡片一次校验。',
                '留给读者\n你最常遇到的排版翻车是什么？',
                '欢迎交流\n在评论区分享你的工作流。',
            ]
            blocks = [
                ('heading', title),
                ('heading', '一次简单的实验'),
                ('paragraph', '原稿 & <strong>文字</strong>'),
                ('quote', '坐下聊聊'),
                ('image', '雨后的书桌'),
                ('item', '一扇窗'),
                ('code', 'for item in items:\n    print("中文", item)'),
            ]
            layout.render_package(root, title, blocks, cards)

            article = root / 'wechat/article.html'
            self.assertTrue(article.read_bytes().startswith(codecs.BOM_UTF8))
            source = article.read_text('utf-8-sig')
            self.assertNotIn(title, source)
            self.assertNotIn('<strong>', source)
            self.assertIn('图注　雨后的书桌', source)
            self.assertNotIn('<img', source)
            self.assertIn('&#160;&#160;&#160;&#160;', source)
            layout.validate_html(article)

            preview = (root / 'wechat/preview.html').read_text('utf-8')
            self.assertTrue(preview.startswith('<!doctype html>'))
            self.assertIn('<meta charset="UTF-8">', preview)
            self.assertIn(source, preview)

            images = {
                root / 'wechat/cover-wide.jpg': (2100, 900),
                root / 'wechat/cover-square.jpg': (1080, 1080),
            }
            images.update({root / 'xhs' / f'card-{i:02d}.jpg': (1080, 1440) for i in range(1, len(cards) + 1)})
            for file, size in images.items():
                with Image.open(file) as picture:
                    self.assertEqual((picture.format, picture.mode, picture.size), ('JPEG', 'RGB', size))
                    picture.verify()

            keep = root / 'xhs/other.jpg'
            keep.touch()
            layout.render_package(root, title, blocks, cards[:4])
            self.assertEqual(len(list((root / 'xhs').glob('card-*.jpg'))), 4)
            self.assertTrue(keep.exists())

    def test_whitelist_rejects_disallowed_fragments(self):
        hostile = [
            '<svg/>',
            '<img src="data:image/png,abc"/>',
            '<p onclick="noop()"/>',
            '<section style="background:url(file:///bad)"/>',
            '<p>unwrapped</p>',
            '<span leaf="">safe</span>tail',
            '<span leaf=""><span leaf="">nested</span></span>',
            '<section class="body"/>',
            '<p style="display:grid"/>',
            '<script/>',
        ]
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / 'article.html'
            valid = '<section><p><span leaf="">valid</span></p></section>'
            for fragment in hostile:
                with self.subTest(fragment=fragment):
                    path.write_text(valid.replace('</section>', fragment + '</section>'), encoding='utf-8-sig')
                    with self.assertRaises(ValueError):
                        layout.validate_html(path)
            path.write_text(valid, encoding='utf-8')
            with self.assertRaises(ValueError):
                layout.validate_html(path)

    def test_text_never_leaves_its_box(self):
        field = Image.new('L', (520, 500), 0)
        box = (20, 35, 495, 419)
        layout._draw_text(
            ImageDraw.Draw(field),
            '一段原样保留的长标题：\n山脚下的书房 101，以及 Serif & Rhythm。',
            box,
            110,
            255,
        )
        x1, y1, x2, y2 = field.getbbox()
        self.assertTrue(x1 >= box[0] and y1 >= box[1] and x2 <= box[2] and y2 <= box[3])
        with self.assertRaisesRegex(ValueError, 'too long'):
            layout._draw_text(ImageDraw.Draw(field), '长标题' * 40, (10, 10, 30, 30), 40, 255)

    def test_render_failure_keeps_existing_outputs(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            path = root / 'wechat/article.html'
            path.parent.mkdir()
            path.write_bytes(b'previous')
            with self.assertRaises(ValueError):
                layout.render_package(root, '标题', [('wrong', '内容')], ['封面'])
            self.assertEqual(path.read_bytes(), b'previous')

    def test_all_builtin_themes_render_and_stay_within_artwork_bounds(self):
        blocks = [('paragraph', '这是一个用于验证多主题渲染的测试段落。'), ('quote', '保持简洁')]
        cards = ['封面标题', '第二张卡片\n简短正文内容。', '第三张卡片', '第四张卡片']
        for name, theme in THEMES.items():
            with self.subTest(theme=name), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                layout.render_package(root, '多主题测试', blocks, cards, theme=name)
                layout.validate_html(root / 'wechat/article.html')
                # Verify procedural artwork never bleeds above its designated top y=980 box.
                canvas = Image.new('RGB', (1080, 1440), theme.paper)
                layout._artwork(ImageDraw.Draw(canvas), (0, 980, 1080, 1440), 1.0, theme)
                paper_rgb = ImageColor.getrgb(theme.paper)
                top_strip = canvas.crop((0, 0, 1080, 979))
                self.assertEqual(set(top_strip.getdata()), {paper_rgb})

        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaisesRegex(ValueError, 'Unknown theme'):
                layout.render_package(Path(temporary), '标题', blocks, cards, theme='nonexistent')


if __name__ == '__main__':
    unittest.main()
