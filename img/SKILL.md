---
name: img
description: Use when the user types `img`, `$img`, or `/img` and wants a short English trigger to extract visual style from images or videos, archive character/scene styles, generate prompts from saved styles, and create images in Codex after ratio confirmation.
---

# Img

这是 `media-style-archive` 的英文短入口 skill。

适用于这些简短触发：

- `img`
- `/img`
- “analyze this image style”
- “use this style for a new prompt”
- “optimize this prompt with the saved style”

## 执行规则

- 实际流程与 `media-style-archive` 完全一致。
- If the current host is WorkBuddy, follow the main skill's once-per-day WorkBuddy update check before continuing.
- 先识别任务属于：
  - style extraction
  - style archive management
  - prompt generation from saved style
  - prompt optimization without changing concrete requirements
  - Codex image generation after ratio confirmation
- 分类必须明确为 `character` 或 `scene`。
- 对纯色背景角色图，优先提取角色设计与细节画风。
- Before generating images, ratio confirmation is mandatory. Allowed ratios only:
  - `16:9`
  - `9:16`
  - `1:1`
  - `4:3`
  - `3:4`
  - `21:9`
- No ratio confirmation, no image generation.

## 实施

- 需要脚本或项目归档时，复用主 skill：
  - `../media-style-archive/scripts/style_archive.py`
  - `../media-style-archive/projects/`
- 需要完整规则时，读取主 skill：
  - `../media-style-archive/SKILL.md`
