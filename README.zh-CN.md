# social-draft-kit

[English README](./README.md)

面向创作者与 AI Agent 工作流的 **微信公众号 + 小红书双平台离线排版、视觉封面/轮播卡片渲染、草稿清单校验与风控前检 CLI 工具包**。

所有排版、生图、校验与风控扫描均 **100% 本地离线完成**，不自动触碰线上发布后台，把最容易翻车的格式崩坏、尺寸不符、路径越界与敏感导流问题提前拦截在发稿之前。

## 核心能力

- **微信编辑器白名单 HTML 编译与校验**：将 Markdown 转为带 UTF-8 BOM 的纯内联 `<section><span leaf="">` 片段，自动处理中式标点与代码块字符转义，拒绝 `<svg>`、`onclick`、外链样式等白名单外节点。
- **离线视觉封面与 3:4 轮播卡片渲染**：基于 Pillow 离线生成微信横版封面（`2100×900`）、方版封面（`1080×1080`）与小红书 3:4 轮播图（`1080×1440`），支持按真实字形边界自适应缩放与避头尾换行，并附带浏览器一键复制预览页。
- **不泄密的离线风控前检**：把「可能触发机器审核」「内容实质问题」「需人工核实事实」分三类定位到具体字段与行号；自动区分警示语句与违规引导，且绝不在报告中回显手机号、外链或私人文件名。
- **双平台草稿清单与路径安全门禁**：强制校验 `action == "save_draft"`、标题/摘要字数上限、图片尺寸与格式，并拦截路径穿越（`../`）与符号链接。
- **标准开源工程与 Codex 自动化**：内置 GitHub Actions 跨版本单测矩阵与 `openai/codex-action@v1` PR 自动代码审查工作流。

## 安装

```bash
pip install -e .
```

> **字体说明**：macOS 自动使用系统宋体/黑体；Linux / CI 环境建议安装 `fonts-noto-cjk`，或通过环境变量 `SOCIAL_DRAFT_FONT_SERIF`、`SOCIAL_DRAFT_FONT_SANS` 指定本地字体路径。

## 快速上手

从单篇 Markdown 或素材目录一键生成双平台草稿包并运行离线预检：

```bash
social-draft build examples/sample-article.md --output ./output --slug reading-notes
```

单独校验已有草稿清单：

```bash
social-draft check-wechat ./output/reading-notes/wechat-draft-manifest.json
social-draft check-xhs ./output/reading-notes/xhs-draft-manifest.json
```

## 运行测试

```bash
python -m unittest discover -s tests -v
```

## 开源协议

MIT License
