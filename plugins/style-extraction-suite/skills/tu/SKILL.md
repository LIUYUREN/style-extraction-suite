---
name: tu
description: Use when the user types `tu`, `$tu`, `图`, or `/图` and wants a short entry for render-style extraction, design-style extraction, style-design synthesis, prompt generation, and Codex image creation after ratio confirmation.
---

# Tu

这是 `media-style-archive` 的短入口 skill。

触发表达包括：

- `图`
- `/图`
- `tu`
- `$tu`
- “帮我出图”
- “分析这张图的风格”
- “按这个参考图写提示词”
- “按这个风格继续生图”

## 执行规则

- 实际流程与 `media-style-archive` 完全一致。
- 先判断任务是：
  - 画风提取
  - 设计风格提取
  - 风格设计聚合
  - 基于风格档案生成提示词
  - 基于已有提示词做风格优化
  - 在 Codex 中继续生图
- 再判断系统：
  - `render`
  - `design`
  - `combo`
- 若是 `design`，类型必须明确为：
  - `character`
  - `scene`
  - `prop`
  - `style`
- 若用户没说清，按主 skill 的可视化交互规则先输出选择板。
- 如果当前宿主是 WorkBuddy，先按主 skill 的 WorkBuddy 版本检查规则做每日一次轻量检查。
- `design.style` 不接受直接上传图片；必须改走已有设计档案聚合。
- 生图前必须确认比例，只允许：
  - `16:9`
  - `9:16`
  - `1:1`
  - `4:3`
  - `3:4`
  - `21:9`
- 未确认比例前，不要生图。

## 实施

- 完整规则读取主 skill：
  - `../media-style-archive/SKILL.md`
- 需要落项目、建 profile、聚合 style design、生成 prompt 包时，使用：
  - `../media-style-archive/scripts/style_archive.py`
  - `../media-style-archive/projects/`
