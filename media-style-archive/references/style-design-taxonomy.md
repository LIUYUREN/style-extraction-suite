# Style Design Taxonomy

`design.style` 不做开放式抽象，默认只沿这 3 个主轴泛化。

持久化注册表文件：

- `references/style-design-taxonomy.json`

脚本命令：

```bash
python3 scripts/style_archive.py taxonomy-list
python3 scripts/style_archive.py taxonomy-add --axis story_type_axis --value <new_value>
```

以下是默认初始值：

## 1. 大的画风类型

- `动漫动画`
- `写实电影电视`

## 2. 观众性别取向

- `男性`
- `女性`
- `通用`

## 3. 故事类型取向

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

## 扩展规则

- 默认必须先选 1 个大的画风类型。
- 默认必须先选 1 个观众性别取向。
- 默认必须先选 1 个故事类型取向。
- 若预设不够，可增加自定义故事类型扩展，但不要绕开主轴。
