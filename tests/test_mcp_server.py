import io
import json
import tempfile
import unittest
from pathlib import Path

from social_draft_kit.mcp_server import handle_message, serve_stdio


class McpServerTests(unittest.TestCase):
    def test_initialize_and_tools_list(self):
        init = handle_message({'jsonrpc': '2.0', 'id': 1, 'method': 'initialize', 'params': {'protocolVersion': '2024-11-05'}})
        self.assertEqual(init['result']['serverInfo']['name'], 'social-draft-kit')
        self.assertIn('tools', init['result']['capabilities'])

        self.assertIsNone(handle_message({'jsonrpc': '2.0', 'method': 'notifications/initialized'}))

        listed = handle_message({'jsonrpc': '2.0', 'id': 2, 'method': 'tools/list'})
        names = [tool['name'] for tool in listed['result']['tools']]
        self.assertEqual(
            names,
            ['build_draft_package', 'list_themes', 'check_wechat_manifest', 'check_xhs_manifest', 'run_risk_check'],
        )

        themes_res = handle_message(
            {'jsonrpc': '2.0', 'id': 3, 'method': 'tools/call', 'params': {'name': 'list_themes', 'arguments': {}}}
        )
        self.assertFalse(themes_res['result']['isError'])
        theme_names = [item['name'] for item in json.loads(themes_res['result']['content'][0]['text'])]
        self.assertEqual(theme_names, ['editorial', 'forest', 'midnight', 'warm-sand'])

    def test_stdio_roundtrip_build_and_risk_check(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            src = root / 'post.md'
            src.write_text('# MCP 测试笔记\n\n这是一个用离线 MCP 打包的测试段落，用来验证双平台草稿生成。\n', encoding='utf-8')
            out = root / 'out'

            requests = [
                {'jsonrpc': '2.0', 'id': 1, 'method': 'ping'},
                {
                    'jsonrpc': '2.0',
                    'id': 2,
                    'method': 'tools/call',
                    'params': {
                        'name': 'build_draft_package',
                        'arguments': {'source': str(src), 'output': str(out), 'slug': 'mcp-demo'},
                    },
                },
                {
                    'jsonrpc': '2.0',
                    'id': 3,
                    'method': 'tools/call',
                    'params': {
                        'name': 'run_risk_check',
                        'arguments': {'text': '欢迎加微信报名，全网最低价。', 'platform': '小红书'},
                    },
                },
                {
                    'jsonrpc': '2.0',
                    'id': 4,
                    'method': 'tools/call',
                    'params': {'name': 'check_wechat_manifest', 'arguments': {'manifest': str(root / 'missing.json')}},
                },
            ]
            stdin = io.StringIO('\n'.join(json.dumps(r, ensure_ascii=False) for r in requests) + '\n')
            stdout = io.StringIO()
            self.assertEqual(serve_stdio(stdin, stdout), 0)

            responses = [json.loads(line) for line in stdout.getvalue().splitlines() if line.strip()]
            self.assertEqual([r['id'] for r in responses], [1, 2, 3, 4])

            build_res = responses[1]['result']
            self.assertFalse(build_res['isError'])
            payload = json.loads(build_res['content'][0]['text'])
            self.assertTrue((Path(payload['package_dir']) / 'wechat/article.html').is_file())
            self.assertIn('passed', payload['wechat_check'])
            self.assertIn('passed', payload['xhs_check'])

            risk_res = responses[2]['result']
            self.assertFalse(risk_res['isError'])
            report_text = risk_res['content'][0]['text']
            self.assertIn('站外引流', report_text)
            self.assertIn('促销、排名或效果说法', report_text)

            err_res = responses[3]['result']
            self.assertTrue(err_res['isError'])
            self.assertIn('Tool error', err_res['content'][0]['text'])


if __name__ == '__main__':
    unittest.main()
