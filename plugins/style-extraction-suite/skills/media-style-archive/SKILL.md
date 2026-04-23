---
name: media-style-archive
description: Use when the user wants to extract reusable render styles or design styles from images/videos, synthesize style-design systems from saved archives, combine multiple style dimensions, and output Codex-ready generation prompts.
---

# Media Style Archive

用于在 Codex 内做 6 件事：

1. 提取“画风/渲染风格”。
2. 提取“设计风格”，分为 `character`、`scene`、`prop`、`style`。
3. 把已存的角色/场景/道具设计档案，抽象成更泛化的 `style` 设计体系。
4. 组合多个画风与多个设计风格，生成单段最终提示词。
5. 在不改变具体需求的前提下优化已有提示词。
6. 若环境是 Codex 且目标模型为 `gpt-image-2`，在比例确认后直接继续生图；否则输出完整提示词。

## 先判断哪套系统

- `render`：
  - 关注画风、材质呈现、光影、镜头、边缘、颗粒、上色、渲染质感。
  - 仍沿用旧的 `character` / `scene` 二分类。
- `design`：
  - 关注元素设计本身，不讨论画风。
  - 细分为：
    - `character`：外貌、体型、轮廓、五官、发型、服装搭配、配饰系统。
    - `scene`：布景、空间层次、陈设逻辑、功能分区、尺度节奏、氛围线索。
    - `prop`：用途映射、结构拼接、材质分区、表面细节、尺度与握持感。
    - `style`：不直接 ingest 图片；由已存的角色/场景/道具设计档案抽象而来，是更泛化的统一设计体系。

不要把两套系统混成一个概念。

## 任务分类

先明确任务属于哪一种：

- 画风提取
- 设计风格提取
- 风格项目归档
- 风格设计聚合
- 基于已有档案生成提示词
- 基于已有提示词做风格优化
- 在 Codex 中继续生图

若用户表述模糊，先明确：

- 是要抽“画风”还是“设计风格”
- 若是设计风格，类型是 `character` / `scene` / `prop` / `style`
- 最终是要存档、写 prompt，还是直接出图

## WorkBuddy 版本检查

如果当前宿主是 WorkBuddy，且存在：

- `~/.workbuddy/style-extraction-suite/scripts/check_update.py`

则在当天第一次进入主流程前，先轻量执行一次：

```bash
python3 ~/.workbuddy/style-extraction-suite/scripts/check_update.py maybe-notify --target workbuddy
```

规则：

- 24 小时内最多提醒一次。
- 若输出 `status: update_available`，只做简短提示，不阻塞当前任务。
- 升级命令为：

```bash
python3 ~/.workbuddy/style-extraction-suite/scripts/install.py upgrade --target workbuddy
```

- 若没有输出，就继续当前任务，不要额外打断用户。

## 可视化交互要求

当用户没有一次性说清时，不要只丢文字追问。按 `references/interaction-contract.md` 输出可视化选择板：

1. 任务选择
2. 系统选择：`render` / `design` / `combo`
3. 类型选择：
   - `render.character`
   - `render.scene`
   - `design.character`
   - `design.scene`
   - `design.prop`
   - `design.style`
4. 模型选择：
   - `gpt-image-2`
   - `nano-banana-pro`
   - `mj`
   - `seedream`
5. 比例选择：
   - `16:9`
   - `9:16`
   - `1:1`
   - `4:3`
   - `3:4`
   - `21:9`

如果脚本已经生成了 `selection_board.md`，优先按里面的状态继续。

## 不同设计类型该让用户传什么

### `design.character`

- 引导用户上传希望提取“角色设计语言”的图。
- 最好是立绘、定妆、三视图、纯底角色图、同系列角色图。
- 优先分析：
  - 外貌辨识点
  - 体型与比例
  - 脸部与五官结构
  - 发型体块
  - 服装分层与搭配逻辑
  - 配饰系统
  - 线条与边缘处理

### `design.scene`

- 引导用户上传能体现布景与空间组织的场景图。
- 最好有前中后景、陈设关系、功能区、光源布置。
- 优先分析：
  - 空间结构
  - 布景与陈设
  - 主次区域
  - 节奏与尺度
  - 氛围线索

### `design.prop`

- 引导用户上传单个或同体系道具图。
- 需要能看清结构、材质、接口、表面切分、尺寸感。
- 优先分析：
  - 功能到造型的映射
  - 结构拼接逻辑
  - 材质区分
  - 面板/装饰/信息密度
  - 尺度与手感

### `design.style`

- 不支持直接要求用户上传图片来提取。
- 必须从已存的 `design.character` / `design.scene` / `design.prop` 档案里抽象。
- 不做开放式抽象，必须先落到受约束的 taxonomy：
  - 大的画风类型：`动漫动画` / `写实电影电视`
  - 观众性别取向：`男性` / `女性` / `通用`
  - 故事类型取向：
    - `东方玄幻/仙侠`
    - `西方奇幻`
    - `都市写实`
    - `都市异能/幻想`
    - `都市言情`
    - `东方古代/仙侠言情`
    - `西方古代/中世纪/奇幻言情`
    - `硬科幻/太空歌剧`
    - `科幻幻想/科幻奇幻`
    - `异世界幻想`
- 在这三轴确定后，再提炼跨元素成立的统一设计原则。
- 需要持续更新时，重新读取已有档案并刷新聚合结果，不要伪装成单次固定结论。
- 若现有故事类型不够，允许用户临时新增自定义故事类型扩展，但不要替换这三个主轴本身。
- 这三个主轴的候选值来自持久化注册表：
  - `references/style-design-taxonomy.json`
- 若要新增候选值，直接更新注册表，不要再把新值写死进 skill。

## 工作流

### 1. 提取画风 `render`

1. 判断输入是本地图片、本地视频、图片 URL、视频 URL。
2. 判断是 `character` 还是 `scene`。
3. ingest：

```bash
python3 scripts/style_archive.py ingest \
  --project <project_name> \
  --category <character|scene> \
  --style <style_name> \
  --source <path_or_url> \
  --media-kind <image|video>
```

4. 如需模板：

```bash
python3 scripts/style_archive.py scaffold-profile \
  --project <project_name> \
  --category <character|scene> \
  --style <style_name>
```

5. 完成分析后保存：

```bash
python3 scripts/style_archive.py save-profile \
  --project <project_name> \
  --category <character|scene> \
  --style <style_name> \
  --analysis-file <analysis.json>
```

### 2. 提取设计风格 `design.character|scene|prop`

1. 明确设计类型。
2. 先指导用户上传对应参考图。
3. ingest：

```bash
python3 scripts/style_archive.py ingest-design \
  --project <project_name> \
  --design-type <character|scene|prop> \
  --style <style_name> \
  --source <path_or_url> \
  --media-kind <image|video>
```

4. 生成模板：

```bash
python3 scripts/style_archive.py scaffold-design-profile \
  --project <project_name> \
  --design-type <character|scene|prop> \
  --style <style_name>
```

5. 完成分析后保存：

```bash
python3 scripts/style_archive.py save-design-profile \
  --project <project_name> \
  --design-type <character|scene|prop> \
  --style <style_name> \
  --analysis-file <analysis.json>
```

### 3. 聚合 `design.style`

先从已存的角色/场景/道具设计档案构建聚合工作区：

```bash
python3 scripts/style_archive.py build-style-design \
  --project <project_name> \
  --style <style_name> \
  --broad-visual-type <动漫动画|写实电影电视> \
  --audience-gender-tilt <男性|女性|通用> \
  --story-type-axis <预设故事类型> \
  --custom-story-type <可选自定义扩展> \
  --character-style <style_a> \
  --scene-style <style_b> \
  --prop-style <style_c>
```

这会生成：

- `source_bundle.json`
- `profile.template.json`

其中 `design.style` 的抽象必须围绕这三个主轴，不接受完全开放式命名。

如需持久化新增 taxonomy 值：

```bash
python3 scripts/style_archive.py taxonomy-list
python3 scripts/style_archive.py taxonomy-add --axis story_type_axis --value <new_value>
```

然后让模型读取这些来源档案，提炼跨元素统一原则，再用：

```bash
python3 scripts/style_archive.py save-design-profile \
  --project <project_name> \
  --design-type style \
  --style <style_name> \
  --analysis-file <analysis.json>
```

### 4. 用单一画风档案写 prompt

```bash
python3 scripts/style_archive.py scaffold-prompt \
  --project <project_name> \
  --category <character|scene> \
  --style <style_name> \
  --mode <from-scratch|optimize> \
  --model <gpt-image-2|nano-banana-pro|mj|seedream> \
  --prompt-family <person|scene|ecommerce|storyboard> \
  --brief-file <brief.txt> \
  --existing-prompt-file <existing_prompt.txt> \
  --ratio <ratio>
```

### 5. 组合多个画风与设计风格写 prompt

```bash
python3 scripts/style_archive.py scaffold-combo-prompt \
  --project <project_name> \
  --mode <from-scratch|optimize> \
  --render-category <character|scene> \
  --render-style <render_style> \
  --design-style <character:style_a> \
  --design-style <scene:style_b> \
  --design-style <prop:style_c> \
  --design-style <style:style_d> \
  --model <gpt-image-2|nano-banana-pro|mj|seedream> \
  --brief-file <brief.txt> \
  --existing-prompt-file <existing_prompt.txt> \
  --ratio <ratio>
```

要求：

- 画风与设计风格可以同时选。
- 也可以只选设计风格，不选画风。
- `design.style` 可以和具体 `character/scene/prop` 设计一起使用。
- 最终默认只输出一段完整 prompt。

## 生图规则

- 生图前必须确认比例，只允许：
  - `16:9`
  - `9:16`
  - `1:1`
  - `4:3`
  - `3:4`
  - `21:9`
- 未确认比例前，不要生图。
- 若目标模型是 `gpt-image-2` 且当前环境是 Codex，可继续用 Codex 生图。
- 若不是 Codex，或目标模型不是 `gpt-image-2`，直接输出完整 prompt，不伪装成已出图。
- 默认 prompt 设计优先对 `gpt-image-2` 友好；若用户指定其他模型，再切换到对应框架。

## 输出原则

- 默认极简输出。
- 除非用户明确要求，否则不解释分析过程。
- 默认只给一段最终 prompt，不拆成正负两段。
- `optimize` 模式只能补风格层，不改用户的主体、动作、关系、镜头意图。
- 设计风格描述只写元素设计规则，不把画风词误混进设计体系。

## 项目结构

```text
projects/
  <project_slug>/
    character/
      <render_style_slug>/
    scene/
      <render_style_slug>/
    design/
      character/
        <design_style_slug>/
      scene/
        <design_style_slug>/
      prop/
        <design_style_slug>/
      style/
        <design_style_slug>/
    compositions/
      <timestamp>-draft/
```

## 何时读取 references

- 渲染风格 schema：`references/profile-schema.md`
- 设计风格 schema：`references/design-profile-schema.md`
- Prompt 输出包：`references/prompt-output-template.md`
- Prompt 组装规则：`references/prompt-system.md`
- 模型框架：`references/model-prompt-frameworks.md`
- 风格设计 taxonomy：`references/style-design-taxonomy.md`
- taxonomy 注册表：`references/style-design-taxonomy.json`
- 可视化交互：`references/interaction-contract.md`
- 比例与 2K 映射：`references/ratio-spec.md`

## 失败处理

- 输入是视频但没有 `ffmpeg`：停止抽帧，说明缺依赖。
- `design.style` 被要求直接 ingest 图片：指出不支持，并改走聚合流程。
- 分类模糊：先确认，不要硬落目录。
- 用户未确认比例：不要生图。
