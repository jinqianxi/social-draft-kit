# social-draft-kit

[English README](./README.md) · [**在线零安装离线工作台（打开即用）**](https://jinqianxi.github.io/social-draft-kit/) · [更新日志](./CHANGELOG.md) · [安全策略](./SECURITY.md)

[![CI](https://github.com/jinqianxi/social-draft-kit/actions/workflows/ci.yml/badge.svg)](https://github.com/jinqianxi/social-draft-kit/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](./LICENSE)

面向创作者与 AI Agent（Codex / Claude Desktop / Cursor 等）的 **微信公众号 + 小红书双平台离线排版、多主题封面与 3:4 卡片渲染、草稿清单安全校验、可扩展风控前检 CLI 与零依赖 MCP Server**。

所有排版、生图、校验与风控扫描均 **100% 本地离线完成**，不自动触碰线上发布后台，把最容易翻车的格式崩坏、尺寸不符、路径越界与限流导流问题提前拦截在发稿之前。

## 4 套内置离线视觉主题

全部由 Pillow 从 [`examples/sample-article.md`](./examples/sample-article.md) 纯本地离线渲染（无需浏览器、无需云端生图 API）。可在 [在线演示站](https://jinqianxi.github.io/social-draft-kit/) 实时切换预览：

| `forest` 森墨山水 | `editorial` 瑞士杂志 | `midnight` 午夜极客 | `warm-sand` 暖沙手账 |
| :---: | :---: | :---: | :---: |
| ![forest](./docs/assets/theme-forest-card.jpg) | ![editorial](./docs/assets/theme-editorial-card.jpg) | ![midnight](./docs/assets/theme-midnight-card.jpg) | ![warm-sand](./docs/assets/theme-warm-sand-card.jpg) |

## 核心能力

- **微信编辑器白名单 HTML 编译与校验**：将 Markdown 转为带 UTF-8 BOM 的纯内联 `<section><span leaf="">` 片段，自动处理中式标点与代码块字符转义，拒绝 `<svg>`、`onclick`、外链样式等白名单外节点。
- **4 套杂志风离线视觉渲染**：支持 `forest`、`editorial`、`midnight`、`warm-sand` 一键切换，本地离线生成微信双封面（`2100×900` + `1080×1080`）与小红书 3:4 轮播图（`1080×1440`），按真实字形边界自适应缩放与避头尾换行。
- **不泄密的离线风控前检 + 自定义规则**：把「可能触发机器审核」「内容实质问题」「需人工核实事实」分三类定位到具体字段与行号；自动区分警示语句与违规引导，绝不回显手机号/外链/私人文件名，支持 `--rules` 挂载团队自定义 JSON 规则。
- **本地配图压缩与 EXIF/GPS 隐私剥离**：自动将 Markdown 引用的过大本地图片缩放到公众号友好宽度（最大 1440px）、剔除照片里的拍摄定位与设备 EXIF 隐私，并拦住路径穿越与符号链接。
- **打开即用的浏览器离线工作台 + 本地预览服务（`social-draft serve`）**：无需安装即可在[浏览器工作台](https://jinqianxi.github.io/social-draft-kit/)实时排版复制、导出 2100×900 / 1080×1440 图片与排雷（零数据上传），也支持本地 `social-draft serve` 一键起预览服务。
- **零依赖原生 MCP Server（`social-draft-mcp`）**：基于标准 JSON-RPC 2.0 stdio，直接暴露 `build_draft_package`、`list_themes`、`run_risk_check`、`check_wechat_manifest`、`check_xhs_manifest` 五个工具给任意 AI Agent 调用。
- **双平台草稿清单与路径安全门禁**：强制校验 `action == "save_draft"`、标题/摘要字数上限、图片尺寸与格式，并拦截路径穿越（`../`）与符号链接。

## 安装

```bash
pip install git+https://github.com/jinqianxi/social-draft-kit.git@v0.4.0
# 或直接从 GitHub Releases 下载预构建 .whl 安装包，或本地开发模式：
pip install -e .
```

> **字体说明**：macOS 自动使用系统宋体/黑体；Linux / CI 环境建议安装 `fonts-noto-cjk`，或通过环境变量 `SOCIAL_DRAFT_FONT_SERIF`、`SOCIAL_DRAFT_FONT_SANS` 指定本地字体路径。

## CLI 快速上手

```bash
# 1. 查看全部内置主题
social-draft themes

# 2. 生成双平台草稿包（指定主题 + 自定义风控规则）
social-draft build examples/sample-article.md \
  --theme editorial \
  --rules examples/custom-rules.json \
  --output ./output \
  --slug reading-notes

# 3. 独立运行离线风控前检（不生成图片）
social-draft risk-check examples/sample-article.md \
  --platform 小红书 \
  --rules examples/custom-rules.json \
  --out ./risk-report.md
```

## 接入 AI Agent（MCP Server）

```json
{
  "mcpServers": {
    "social-draft-kit": {
      "command": "social-draft-mcp"
    }
  }
}
```

## 运行测试

```bash
python -m unittest discover -s tests -v
```

## 开源协议

MIT License
