# Prompt System

目标：输出一段最终 prompt，可面向：

- `gpt-image-2`
- `nano-banana-pro`
- `mj`
- `seedream`

默认先按 `gpt-image-2` 最友好的自然语言写法组织；若用户指定其他模型，再切换到对应框架。

## 原则

- 只输出最终 prompt，不解释。
- 不把模块名、分类名、推理过程暴露给用户。
- 先写主体、动作、场景与用途，再补设计语言、画风、镜头、光影、材质、气氛和限制。
- 设计风格与画风是正交维度，能组合，但不能互相替代。
- 只拼接和当前任务有关的片段，宁少勿杂。
- 不要把多个互相冲突的风格硬拼在一起。
- 若用户已有 prompt，只增强风格层，不改主体需求。

## 组装顺序

1. 用户核心需求
2. 画幅与输出目标
3. 设计风格核心总结
4. 画风档案核心总结
5. 选中的 prompt module 片段
6. 模型框架约束
7. 保真约束
8. 必要的避免项

## 何时读模块

- 人物主导：读 `prompt-modules/person.md`
- 环境/空间主导：读 `prompt-modules/scene.md`
- 商品/广告：读 `prompt-modules/ecommerce.md`
- 分镜/镜头设计：读 `prompt-modules/storyboard.md`

如一个请求同时跨多个方向，只读取必要片段组合，不要整页照搬。

## 设计风格拼装规则

- `design.character`：补外貌、体型、服装系统、配饰系统、轮廓和线条语言。
- `design.scene`：补布景、空间节奏、功能区、陈设和氛围线索。
- `design.prop`：补用途映射、结构拼接、材质区分、尺度与表面细节。
- `design.style`：先补 taxonomy 主轴，再补跨角色/场景/道具统一成立的设计原则。

## 模型框架

- 读取 `references/model-prompt-frameworks.md`
- `gpt-image-2`：优先自然语言完整描述
- `nano-banana-pro`：更紧凑、更显式
- `mj`：高信号、压缩表达
- `seedream`：强调设计逻辑、材质和成片感

## 输出标准

- 默认英文
- 单段
- 不输出“正向/负向提示词：”
- 不输出“解释如下”
