# Design Profile Schema

这是 `design` 系统专用 schema。只描述元素设计语言，不描述画风。

## 通用必填字段

```json
{
  "style_name": "string",
  "design_type": "character | scene | prop | style",
  "design_scope": "一句话说明这套设计约束什么范围",
  "design_summary": "2-4 句总结",
  "shape_language": ["大形、中形、小形的组织规律"],
  "silhouette_and_proportion": ["轮廓识别、体块节奏、比例倾向"],
  "line_and_edge_language": ["线条粗细、转折、边缘处理、切面感"],
  "detail_density": "low | medium | high | mixed + 简短说明",
  "color_strategy": ["配色、点缀色、功能色、分区用色逻辑"],
  "material_language": ["材质类别与表面处理规律"],
  "motif_keywords": ["反复出现的造型母题、符号、结构习惯"],
  "prompt_keywords": ["适合复用的设计风格词"],
  "negative_keywords": ["需要抑制的设计偏移词"]
}
```

## `character` 额外字段

- `appearance_traits`
- `body_design`
- `face_design`
- `hair_design`
- `wardrobe_system`
- `accessory_system`

## `scene` 额外字段

- `layout_structure`
- `set_dressing`
- `spatial_rhythm`
- `atmosphere_cues`

## `prop` 额外字段

- `function_and_form`
- `construction_logic`
- `surface_breakup`
- `scale_and_handfeel`

## `style` 额外字段

- `broad_visual_type`
- `audience_gender_tilt`
- `story_type_axis`
- `custom_story_type_extensions`
- `unifying_principles`
- `character_design_links`
- `scene_design_links`
- `prop_design_links`
- `style_indexes`

## 约束

- 不要把笔触、上色方式、镜头颗粒误写成设计语言。
- `design.style` 不能从单张图直接得出，必须至少引用已有设计档案。
- `design.style` 必须先落到 taxonomy：
  - 大的画风类型：来自 `style-design-taxonomy.json`
  - 观众性别取向：来自 `style-design-taxonomy.json`
  - 故事类型取向：来自 `style-design-taxonomy.json`
- 先找共性，再写规则；不要把偶发细节误写成风格本体。
