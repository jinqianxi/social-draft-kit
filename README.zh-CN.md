# social-draft-kit

[English README](./README.md)

[![CI](https://github.com/jinqianxi/social-draft-kit/actions/workflows/ci.yml/badge.svg)](https://github.com/jinqianxi/social-draft-kit/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](./LICENSE)

面向创作者与 AI Agent（Codex / Claude Desktop / Cursor 等）的 **微信公众号 + 小红书双平台离线排版、封面/3:4 卡片渲染、草稿清单校验、风控前检 CLI 与零依赖 MCP Server**。

所有排版、生图、校验与风控扫描均 **100% 本地离线完成**，不自动触碰线上发布后台，把最容易翻车的格式崩坏、尺寸不符、路径越界与限流导流问题提前拦截在发稿之前。

## 离线生图效果预览

以下全部由 Pillow 从 [`examples/sample-article.md`](./examples/sample-article.md) 纯本地离线渲染（无需浏览器、无需云端生图 API）：

| 公众号横版封面（`2100×900`） | 公众号方版封面（`1080×1080`） |
| :---: | :---: |
| ![公众号横版封面](./docs/assets/wechat-cover-wide.jpg) | ![公众号方版封面](./docs/assets/wechat-cover-square.jpg) |

| 小红书轮播卡 01（`1080×1440`） | 小红书轮播卡 02（`1080×1440`） |
| :---: | :---: |
| ![小红书卡片 01](./docs/assets/xhs-card-01.jpg) | ![小红书卡片 02](./docs/assets/xhs-card-02.jpg) |

## 核心能力

- **微信编辑器白名单 HTML 编译与校验**：将 Markdown 转为带 UTF-8 BOM 的纯内联 `<section><span leaf="">` 片段，自动处理中式标点与代码块字符转义，拒绝 `<svg>`、`onclick`、外链样式等白名单外节点。
- **离线视觉封面与 3:4 轮播卡片渲染**：基于 Pillow 离线生成微信双封面（`2100×900` + `1080×1080`）与小红书 3:4 轮播图（`1080×1440`），按真实字形边界自适应缩放与中文避头尾换行，并附带浏览器一键复制预览页。
- **不泄密的离线风控前检**：把「可能触发机器审核」「内容实质问题」「需人工核实事实」分三类定位到具体字段与行号；自动区分警示语句与违规引导，绝不在报告中回显手机号、外链或私人文件名。
- **零依赖原生 MCP Server（`social-draft-mcp`）**：基于标准 JSON-RPC 2.0 stdio，直接暴露 `build_draft_package`、`run_risk_check`、`check_wechat_manifest`、`check_xhs_manifest` 四个工具给任意 AI Agent 调用。
- **双平台草稿清单与路径安全门禁**：强制校验 `action == "save_draft"`、标题/摘要字数上限、图片尺寸与格式，并拦截路径穿越（`../`）与符号链接。

## 安装

```bash
pip install git+https://github.com/jinqianxi/social-draft-kit.git@v0.2.0
# 或本地开发模式：
pip install -e .
```

> **字体说明**：macOS 自动使用系统宋体/黑体；Linux / CI 环境建议安装 `fonts-noto-cjk`，或通过环境变量 `SOCIAL_DRAFT_FONT_SERIF`、`SOCIAL_DRAFT_FONT_SANS` 指定本地字体路径。

## CLI 快速上手

从单篇 Markdown 或素材目录一键生成双平台草稿包并运行离线预检：

```bash
social-draft build examples/sample-article.md --output ./output --slug reading-notes
```

独立运行离线风控前检（不生成图片）：

```bash
social-draft risk-check examples/sample-article.md --platform 小红书 --out ./risk-report.md
```

单独校验已有草稿清单：

```bash
social-draft check-wechat ./output/reading-notes/wechat-draft-manifest.json
social-draft check-xhs ./output/reading-notes/xhs-draft-manifest.json
```

## 接入 AI Agent（MCP Server）

在 Claude Desktop / Codex / Cursor 等支持 MCP 的客户端配置中加入：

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
