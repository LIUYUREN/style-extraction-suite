# Render Style Profile Schema

这是 `render` 系统专用 schema，只描述画风/渲染风格，不描述设计语言。

## 必填字段

```json
{
  "style_name": "string",
  "category": "character | scene",
  "style_scope": "一句话说明这个档案约束什么渲染范围",
  "style_summary": "2-4 句总结",
  "medium": "例如 anime cel shading / painterly concept art / cinematic 3D",
  "color_palette": ["主色或配色关系"],
  "saturation": "low | medium | high | mixed + 简短说明",
  "brightness": "low | medium | high | mixed + 简短说明",
  "contrast": "low | medium | high | mixed + 简短说明",
  "depth_and_space": ["景深、透视、层次、空气感"],
  "lighting": ["主光方向、补光、轮廓光、体积光、阴影硬度"],
  "materials": ["皮肤、布料、金属、石材、雾、粒子等材质表现"],
  "rendering_traits": ["线条、边缘控制、笔触、噪点、纹理、细节密度"],
  "effects": ["辉光、炫光、胶片颗粒、色散、雾化、拖影等"],
  "composition_tendencies": ["构图、镜头距离、焦段感、留白、视线引导"],
  "prompt_keywords": ["适合复用的正向风格词"],
  "negative_keywords": ["需要抑制的偏移词"]
}
```

## `character` 额外关注

- 角色受什么渲染方式支配
- 上色分层与阴影边界
- 皮肤、头发、织物、金属的处理差异
- 线条、边缘、局部细节密度

若参考图是纯色背景角色图，仍然要区分：

- 角色设计规则属于 `design.character`
- 画风呈现规则才属于这里

## `scene` 额外关注

- 氛围色与环境光
- 远中近景层次
- 景深、雾、空气透视
- 建筑/自然材质统一性
- 镜头语言与场面调度感

## 约束

- 不得把角色服装设定、道具造型规则误写为 render 风格。
- `prompt_keywords` 用于正向补全。
- `negative_keywords` 用于负向抑制。
- 不得把与内容绑定过强的专有名词误当成风格词。
