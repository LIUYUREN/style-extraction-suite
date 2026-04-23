---
name: fengge-tiqu
description: Use when the user types `fengge-tiqu`, `$fengge-tiqu`, or wants an explicit command-style skill name close to “风格提取” to extract style from image or video references, archive character or scene styles, generate prompts from saved styles, and create images in Codex after ratio confirmation.
---

# Fengge Tiqu

这是 `media-style-archive` 的中文语义主入口。

如果用户想用更明确、不容易和其他 skill 混淆的显式命令，优先使用：

```text
$fengge-tiqu
```

## 执行规则

- 实际流程与 `media-style-archive` 完全一致。
- 如果当前宿主是 WorkBuddy，先按主 skill 的 WorkBuddy 版本检查规则做每日一次轻量检查。
- 支持：
  - 图片/视频/URL 风格提取
  - `character` / `scene` 分类归档
  - 基于风格档案生成提示词
  - 在不改变具体需求的情况下优化已有提示词
  - 在 Codex 中继续生图
- 如果参考图是纯色背景角色图，优先提取角色设计与细节画风。
- 生图前必须确认比例，只允许：
  - `16:9`
  - `9:16`
  - `1:1`
  - `4:3`
  - `3:4`
  - `21:9`
- 未确认比例前，不要生图。

## 实施

- 复用主 skill 的脚本与目录：
  - `../media-style-archive/scripts/style_archive.py`
  - `../media-style-archive/projects/`
- 需要完整规则时，读取主 skill：
  - `../media-style-archive/SKILL.md`
