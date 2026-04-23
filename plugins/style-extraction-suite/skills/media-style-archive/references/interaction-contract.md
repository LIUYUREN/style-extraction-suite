# Interaction Contract

当用户没有一次性说清任务、系统、类型、模型或比例时，用这个顺序输出可视化选择板。

## Step 1. 任务

- `提取画风`
- `提取设计风格`
- `聚合风格设计`
- `生成提示词`
- `优化已有提示词`
- `直接出图`

## Step 2. 系统

- `render`
- `design`
- `combo`

## Step 3. 类型

- `render.character`
- `render.scene`
- `design.character`
- `design.scene`
- `design.prop`
- `design.style`

如果选了 `design.style`，继续补一层 taxonomy：

- 大的画风类型：读取 `style-design-taxonomy.json`
- 观众性别取向：读取 `style-design-taxonomy.json`
- 故事类型取向：读取 `style-design-taxonomy.json`
- 自定义扩展：
  - 允许用户补充，但作为扩展项，不替代主故事类型

## Step 4. 模型

- `gpt-image-2`
- `nano-banana-pro`
- `mj`
- `seedream`

## Step 5. 比例

- `16:9`
- `9:16`
- `1:1`
- `4:3`
- `3:4`
- `21:9`

## 交互要求

- 用表格、状态板或 checklist 样式呈现，不要只写散文式追问。
- 如果 `selection_board.md` 已存在，先复用，不要重新发明结构。
- 用户一旦选定某项，要在后续回答里沿用，不要反复重问。
- 对 `design.style`，默认先收 3 个主轴，再收扩展项。
