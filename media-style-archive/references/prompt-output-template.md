# Prompt Output Template

`scaffold-prompt` 与 `scaffold-combo-prompt` 都会生成标准 prompt 包。

目录形态：

```text
prompt_runs/<timestamp>-draft/
  prompt_packet.json
  ratio_confirmation.txt
  preserved_requirements.txt
  selection_board.md
  full_prompt.txt

compositions/<timestamp>-draft/
  prompt_packet.json
  ratio_confirmation.txt
  preserved_requirements.txt
  selection_board.md
  full_prompt.txt
```

## 文件用途

- `prompt_packet.json`
  - 机器可读元数据
  - 记录 `mode`、`ratio_status`、允许比例、目标模型、`preferred_delivery`
  - 若是组合任务，还会记录 render style 与 design styles
- `ratio_confirmation.txt`
  - 生图前必须给用户看的标准确认话术
- `preserved_requirements.txt`
  - 明确哪些主体、动作、镜头、用途不能被风格补全改掉
- `selection_board.md`
  - 可视化选择状态
  - 用于在 Codex 对话里继续做类型、风格、模型、比例确认
- `full_prompt.txt`
  - 默认唯一输出
  - 单段最终提示词
  - 根据目标模型切换框架

## 比例确认规则

- 只能使用：
  - `16:9`
  - `9:16`
  - `1:1`
  - `4:3`
  - `3:4`
  - `21:9`
- 如果 `prompt_packet.json` 中 `ratio_status` 是 `pending_confirmation`，不要开始生图。

## 推荐顺序

1. `scaffold-prompt` 或 `scaffold-combo-prompt`
2. 看 `selection_board.md` 确认当前选择
3. 看 `preserved_requirements.txt` 锁定不可改动项
4. 生成或优化 `full_prompt.txt`
5. 让用户确认比例
6. 若是 `gpt-image-2` 且环境是 Codex，再继续生图
