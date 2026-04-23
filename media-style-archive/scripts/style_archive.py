#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import mimetypes
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable


ROOT = Path(__file__).resolve().parents[1]
PROJECTS_DIR = ROOT / "projects"
TAXONOMY_REGISTRY_PATH = ROOT / "references" / "style-design-taxonomy.json"

VALID_RENDER_CATEGORIES = ("character", "scene")
VALID_DESIGN_TYPES = ("character", "scene", "prop", "style")
INGESTABLE_DESIGN_TYPES = ("character", "scene", "prop")
VALID_MEDIA_KINDS = ("image", "video")
VALID_RATIOS = ("16:9", "9:16", "1:1", "4:3", "3:4", "21:9")
VALID_PROMPT_FAMILIES = ("person", "scene", "ecommerce", "storyboard")
VALID_MODELS = ("gpt-image-2", "nano-banana-pro", "mj", "seedream")
DEFAULT_STYLE_BROAD_VISUAL_TYPES = (
    "动漫动画",
    "写实电影电视",
)
DEFAULT_STYLE_AUDIENCE_GENDERS = ("男性", "女性", "通用")
DEFAULT_STYLE_STORY_TYPES = (
    "东方玄幻/仙侠",
    "西方奇幻",
    "都市写实",
    "都市异能/幻想",
    "都市言情",
    "东方古代/仙侠言情",
    "西方古代/中世纪/奇幻言情",
    "硬科幻/太空歌剧",
    "科幻幻想/科幻奇幻",
    "异世界幻想",
)

REQUIRED_RENDER_PROFILE_KEYS = {
    "style_name",
    "category",
    "style_scope",
    "style_summary",
    "medium",
    "color_palette",
    "saturation",
    "brightness",
    "contrast",
    "depth_and_space",
    "lighting",
    "materials",
    "rendering_traits",
    "effects",
    "composition_tendencies",
    "prompt_keywords",
    "negative_keywords",
}

COMMON_DESIGN_PROFILE_KEYS = {
    "style_name",
    "design_type",
    "design_scope",
    "design_summary",
    "shape_language",
    "silhouette_and_proportion",
    "line_and_edge_language",
    "detail_density",
    "color_strategy",
    "material_language",
    "motif_keywords",
    "prompt_keywords",
    "negative_keywords",
}

DESIGN_REQUIRED_PROFILE_KEYS = {
    "character": COMMON_DESIGN_PROFILE_KEYS
    | {
        "appearance_traits",
        "body_design",
        "face_design",
        "hair_design",
        "wardrobe_system",
        "accessory_system",
    },
    "scene": COMMON_DESIGN_PROFILE_KEYS
    | {
        "layout_structure",
        "set_dressing",
        "spatial_rhythm",
        "atmosphere_cues",
    },
    "prop": COMMON_DESIGN_PROFILE_KEYS
    | {
        "function_and_form",
        "construction_logic",
        "surface_breakup",
        "scale_and_handfeel",
    },
    "style": COMMON_DESIGN_PROFILE_KEYS
    | {
        "broad_visual_type",
        "audience_gender_tilt",
        "story_type_axis",
        "custom_story_type_extensions",
        "unifying_principles",
        "character_design_links",
        "scene_design_links",
        "prop_design_links",
        "style_indexes",
    },
}

PROMPT_OUTPUT_FILES = (
    "prompt_packet.json",
    "ratio_confirmation.txt",
    "preserved_requirements.txt",
    "selection_board.md",
    "full_prompt.txt",
)

TAXONOMY_AXIS_SPECS = {
    "broad_visual_type": {
        "label": "大的画风类型",
        "default_values": list(DEFAULT_STYLE_BROAD_VISUAL_TYPES),
    },
    "audience_gender_tilt": {
        "label": "观众性别取向",
        "default_values": list(DEFAULT_STYLE_AUDIENCE_GENDERS),
    },
    "story_type_axis": {
        "label": "故事类型取向",
        "default_values": list(DEFAULT_STYLE_STORY_TYPES),
    },
}


def die(message: str, code: int = 1) -> None:
    print(f"Error: {message}", file=sys.stderr)
    raise SystemExit(code)


def slugify(value: str) -> str:
    cleaned: list[str] = []
    last_dash = False
    for char in value.strip().lower():
        if char.isalnum():
            cleaned.append(char)
            last_dash = False
            continue
        if not last_dash:
            cleaned.append("-")
            last_dash = True
    slug = "".join(cleaned).strip("-")
    if not slug:
        die(f"Cannot derive slug from value: {value!r}")
    return slug


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def default_taxonomy_registry() -> dict:
    return {
        "version": 1,
        "updated_at": now_iso(),
        "axes": {
            axis: {
                "label": spec["label"],
                "values": list(spec["default_values"]),
            }
            for axis, spec in TAXONOMY_AXIS_SPECS.items()
        },
    }


def load_taxonomy_registry() -> dict:
    if not TAXONOMY_REGISTRY_PATH.exists():
        registry = default_taxonomy_registry()
        write_json(TAXONOMY_REGISTRY_PATH, registry)
        return registry
    registry = load_json(str(TAXONOMY_REGISTRY_PATH))
    axes = registry.get("axes")
    if not isinstance(axes, dict):
        die(f"invalid taxonomy registry format: {TAXONOMY_REGISTRY_PATH}")
    changed = False
    for axis, spec in TAXONOMY_AXIS_SPECS.items():
        if axis not in axes:
            axes[axis] = {"label": spec["label"], "values": list(spec["default_values"])}
            changed = True
            continue
        axes[axis].setdefault("label", spec["label"])
        values = axes[axis].get("values")
        if not isinstance(values, list):
            die(f"invalid taxonomy values for axis {axis!r} in {TAXONOMY_REGISTRY_PATH}")
    if changed:
        registry["updated_at"] = now_iso()
        write_json(TAXONOMY_REGISTRY_PATH, registry)
    return registry


def taxonomy_values(axis: str) -> list[str]:
    registry = load_taxonomy_registry()
    values = registry["axes"][axis]["values"]
    return [str(value) for value in values]


def validate_taxonomy_value(axis: str, value: str | None, *, allow_empty: bool = True) -> None:
    if value is None:
        if allow_empty:
            return
        die(f"{axis} is required")
    allowed = taxonomy_values(axis)
    if value not in allowed:
        die(f"{axis} must be one of: {', '.join(allowed)}")


def allocate_run_dir(base: Path, suffix: str) -> Path:
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    for index in range(100):
        name = f"{timestamp}{suffix}" if index == 0 else f"{timestamp}{suffix}-{index}"
        run_dir = base / "prompt_runs" / name
        if not run_dir.exists():
            run_dir.mkdir(parents=True, exist_ok=False)
            return run_dir
    die(f"could not allocate unique run directory under {base / 'prompt_runs'}")
    return base


def allocate_composition_run_dir(project: str, suffix: str) -> Path:
    base = PROJECTS_DIR / slugify(project) / "compositions"
    base.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    for index in range(100):
        name = f"{timestamp}{suffix}" if index == 0 else f"{timestamp}{suffix}-{index}"
        run_dir = base / name
        if not run_dir.exists():
            run_dir.mkdir(parents=True, exist_ok=False)
            return run_dir
    die(f"could not allocate unique composition directory under {base}")
    return base


def render_style_dir(project: str, category: str, style: str) -> Path:
    if category not in VALID_RENDER_CATEGORIES:
        die(f"category must be one of: {', '.join(VALID_RENDER_CATEGORIES)}")
    return PROJECTS_DIR / slugify(project) / category / slugify(style)


def design_style_dir(project: str, design_type: str, style: str) -> Path:
    if design_type not in VALID_DESIGN_TYPES:
        die(f"design-type must be one of: {', '.join(VALID_DESIGN_TYPES)}")
    return PROJECTS_DIR / slugify(project) / "design" / design_type / slugify(style)


def ensure_tree(base: Path) -> None:
    for path in [
        base,
        base / "sources",
        base / "frames",
        base / "prompt_runs",
        base / "renders",
    ]:
        path.mkdir(parents=True, exist_ok=True)


def is_url(value: str) -> bool:
    parsed = urllib.parse.urlparse(value)
    return parsed.scheme in {"http", "https"}


def guess_extension(url: str, content_type: str | None, media_kind: str) -> str:
    if content_type:
        ext = mimetypes.guess_extension(content_type.split(";")[0].strip())
        if ext:
            return ext
    suffix = Path(urllib.parse.urlparse(url).path).suffix
    if suffix:
        return suffix
    return ".mp4" if media_kind == "video" else ".jpg"


def copy_or_download_source(source: str, destination_dir: Path, media_kind: str) -> Path:
    destination_dir.mkdir(parents=True, exist_ok=True)
    if is_url(source):
        request = urllib.request.Request(
            source,
            headers={"User-Agent": "media-style-archive/2.0"},
        )
        with urllib.request.urlopen(request) as response:
            content_type = response.headers.get("Content-Type")
            ext = guess_extension(source, content_type, media_kind)
            out_path = destination_dir / f"source{ext}"
            out_path.write_bytes(response.read())
            return out_path

    source_path = Path(source).expanduser().resolve()
    if not source_path.exists():
        die(f"source not found: {source_path}")
    out_path = destination_dir / source_path.name
    shutil.copy2(source_path, out_path)
    return out_path


def extract_frames(video_path: Path, frame_dir: Path, sample_count: int) -> list[Path]:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        die("ffmpeg is required to extract video frames. Install ffmpeg or provide representative still frames.")
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        die("ffprobe is required alongside ffmpeg to sample video frames.")
    if sample_count < 1:
        die("frame-count must be >= 1")
    frame_dir.mkdir(parents=True, exist_ok=True)
    probe = subprocess.run(
        [
            ffprobe,
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(video_path),
        ],
        capture_output=True,
        text=True,
    )
    if probe.returncode != 0:
        die(probe.stderr.strip() or "ffprobe failed while reading video duration")
    try:
        duration = float(probe.stdout.strip())
    except ValueError as exc:
        raise SystemExit(f"Error: could not parse video duration for {video_path}") from exc
    if duration <= 0:
        die(f"video duration must be > 0, got {duration}")
    for stale in frame_dir.glob("frame-*.*"):
        stale.unlink()
    pattern = frame_dir / "frame-%03d.png"
    fps = sample_count / duration
    cmd = [
        ffmpeg,
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(video_path),
        "-vf",
        f"fps={fps:.6f}",
        "-frames:v",
        str(sample_count),
        str(pattern),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        die(result.stderr.strip() or "ffmpeg failed while extracting frames")
    frames = sorted(frame_dir.glob("frame-*.png"))
    if len(frames) != sample_count:
        die(f"expected {sample_count} frames, extracted {len(frames)}")
    if not frames:
        die("no frames were extracted from video")
    return frames


def load_json(path: str) -> dict:
    json_path = Path(path).expanduser().resolve()
    if not json_path.exists():
        die(f"JSON file not found: {json_path}")
    with json_path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def require_keys(data: dict, keys: Iterable[str]) -> None:
    missing = sorted(key for key in keys if key not in data)
    if missing:
        die(f"analysis JSON missing keys: {', '.join(missing)}")


def write_json(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def read_text(path: str | None) -> str:
    if not path:
        return ""
    text_path = Path(path).expanduser().resolve()
    if not text_path.exists():
        die(f"text file not found: {text_path}")
    return text_path.read_text(encoding="utf-8").strip()


def compact_join(parts: Iterable[str]) -> str:
    return ", ".join(part.strip().rstrip(".,") for part in parts if part and part.strip())


def infer_prompt_family(category: str) -> str:
    return "person" if category == "character" else "scene"


def infer_combo_prompt_family(render_category: str | None, design_profiles: list[dict]) -> str:
    if render_category == "scene":
        return "scene"
    design_types = {profile["design_type"] for profile in design_profiles}
    if "scene" in design_types and "character" not in design_types:
        return "scene"
    return "person"


def prompt_family_clause(prompt_family: str) -> str:
    clauses = {
        "person": "character-driven cinematic image",
        "scene": "environment-led cinematic still",
        "ecommerce": "premium commercial image",
        "storyboard": "feature-film storyboard frame",
    }
    return clauses[prompt_family]


def ratio_clause(ratio: str | None, prompt_family: str) -> str:
    if not ratio:
        return ""
    mapping = {
        "16:9": "composed for a 16:9 cinematic widescreen frame",
        "9:16": "composed for a 9:16 vertical frame",
        "1:1": "composed for a 1:1 square frame",
        "4:3": "composed for a 4:3 classic frame",
        "3:4": "composed for a 3:4 vertical frame",
        "21:9": "composed for a 21:9 ultra-wide cinematic frame",
    }
    clause = mapping[ratio]
    if prompt_family == "storyboard":
        return f"{clause}, with shot readability preserved across the full frame"
    return clause


def model_target_clause(model: str) -> str:
    mapping = {
        "gpt-image-2": "rendered for gpt-image-2 in Codex",
        "nano-banana-pro": "written for Nano Banana Pro with clear subject-to-style separation",
        "mj": "written as a Midjourney-friendly cinematic image prompt",
        "seedream": "written for Seedream with production-design-first visual direction",
    }
    return mapping[model]


def model_guidance_clause(model: str) -> str:
    mapping = {
        "gpt-image-2": "use natural-language instructions with concrete lighting, material, and composition control",
        "nano-banana-pro": "keep directives compact, explicit, and hierarchy-aware",
        "mj": "keep the wording dense, visual, and high-signal without conversational filler",
        "seedream": "emphasize coherent design logic, material read, and premium polish",
    }
    return mapping[model]


def preferred_delivery(model: str) -> str:
    return "generate_in_codex_if_available" if model == "gpt-image-2" else "prompt_only"


def render_profile_template(style_name: str, category: str) -> dict:
    focus = {
        "character": [
            "角色轮廓比例与结构语言",
            "五官、发型、服装、配饰的造型逻辑",
            "皮肤、头发、布料、金属等材质差异化表现",
        ],
        "scene": [
            "空间层次、空气透视与景深组织",
            "环境主色、辅色、光源方向与气氛控制",
            "建筑/自然材质的一致性与镜头语言",
        ],
    }[category]
    return {
        "style_name": style_name,
        "category": category,
        "style_scope": "写一句话说明这个档案主要约束什么风格范围。",
        "style_summary": "用 2-4 句总结整体风格，不写剧情，只写可复用的美术与镜头风格。",
        "medium": "例如 anime cel shading / painterly concept art / cinematic 3D",
        "color_palette": [
            "主色关系 1",
            "主色关系 2",
        ],
        "saturation": "low | medium | high | mixed + 简短说明",
        "brightness": "low | medium | high | mixed + 简短说明",
        "contrast": "low | medium | high | mixed + 简短说明",
        "depth_and_space": [
            "景深、透视、空气感、层次组织",
        ],
        "lighting": [
            "主光、补光、轮廓光、阴影硬度、体积光",
        ],
        "materials": [
            "主要材质表现方式",
        ],
        "rendering_traits": [
            "线条、边缘、纹理、笔触、细节密度",
        ],
        "effects": [
            "颗粒、辉光、雾化、色散、胶片感等",
        ],
        "composition_tendencies": [
            "构图、焦段感、留白、视线引导",
        ],
        "prompt_keywords": [
            "可直接复用的正向风格词",
        ],
        "negative_keywords": [
            "需要压制的错误风格偏移词",
        ],
        "category_focus": focus,
        "analysis_notes": [
            "只写风格，不写剧情。",
            "若参考图是纯色背景角色图，重点分析角色设计与细节画风。",
        ],
    }


def design_profile_template(style_name: str, design_type: str) -> dict:
    common = {
        "style_name": style_name,
        "design_type": design_type,
        "design_scope": "写一句话说明这个档案主要约束什么设计范围。",
        "design_summary": "用 2-4 句总结这套设计语言，不写剧情，只写可复用的设计规则。",
        "shape_language": [
            "大形、中形、小形的组织规律",
        ],
        "silhouette_and_proportion": [
            "轮廓识别、体块节奏、比例倾向",
        ],
        "line_and_edge_language": [
            "线条粗细、转折、边缘处理、切面感",
        ],
        "detail_density": "low | medium | high | mixed + 简短说明",
        "color_strategy": [
            "配色、点缀色、功能色、分区用色逻辑",
        ],
        "material_language": [
            "材质类别与表面处理规律",
        ],
        "motif_keywords": [
            "反复出现的造型母题、符号、结构习惯",
        ],
        "prompt_keywords": [
            "可直接复用的设计风格词",
        ],
        "negative_keywords": [
            "需要避免的设计偏移词",
        ],
        "analysis_notes": [
            "只写设计语言，不写剧情和设定文案。",
            "先找多张参考图的共性，再写规则，不要把单张图偶发细节误判为体系特征。",
        ],
    }
    extras = {
        "character": {
            "appearance_traits": [
                "年龄感、气质、种族/生物特征、外貌辨识点",
            ],
            "body_design": [
                "体型、身材比例、肩腰腿关系、重心倾向",
            ],
            "face_design": [
                "脸型、五官排布、眼鼻口的形状逻辑",
            ],
            "hair_design": [
                "发型分区、体块、装饰、剪影特征",
            ],
            "wardrobe_system": [
                "服装层次、穿法、功能结构、裁片与搭配规律",
            ],
            "accessory_system": [
                "首饰、护具、包件、徽记、挂件等规则",
            ],
        },
        "scene": {
            "layout_structure": [
                "前中后景结构、主次空间、视线动线",
            ],
            "set_dressing": [
                "布景、陈设、建筑/自然元素摆放逻辑",
            ],
            "spatial_rhythm": [
                "疏密、重复、节奏、尺度层级",
            ],
            "atmosphere_cues": [
                "烟雾、天气、光源点位、生活痕迹、功能提示",
            ],
        },
        "prop": {
            "function_and_form": [
                "用途如何映射到造型，功能区如何划分",
            ],
            "construction_logic": [
                "结构拼接、开合、接口、受力和装配规律",
            ],
            "surface_breakup": [
                "面板切分、装饰层、磨损与信息密度",
            ],
            "scale_and_handfeel": [
                "握持感、重量感、尺寸感、接触区域设计",
            ],
        },
        "style": {
            "broad_visual_type": " / ".join(taxonomy_values("broad_visual_type")),
            "audience_gender_tilt": " / ".join(taxonomy_values("audience_gender_tilt")),
            "story_type_axis": " / ".join(taxonomy_values("story_type_axis")),
            "custom_story_type_extensions": [
                "若现有预设不够，再补充自定义故事类型"
            ],
            "unifying_principles": [
                "围绕大画风类型 + 观众性别取向 + 故事类型取向，抽象跨角色、场景、道具都成立的统一设计原则",
            ],
            "character_design_links": [
                "与角色设计相关的抽象规则",
            ],
            "scene_design_links": [
                "与场景设计相关的抽象规则",
            ],
            "prop_design_links": [
                "与道具设计相关的抽象规则",
            ],
            "style_indexes": [
                "可检索的泛化标签，但必须受 taxonomy 约束",
            ],
        },
    }[design_type]
    return common | extras


def render_profile_md(profile: dict) -> str:
    def bullets(items: list[str]) -> str:
        if not items:
            return "- 无"
        return "\n".join(f"- {item}" for item in items)

    return f"""# {profile['style_name']}

类别：`{profile['category']}`

## Scope

{profile['style_scope']}

## Summary

{profile['style_summary']}

## Core

- 媒介/画风：{profile['medium']}
- 饱和度：{profile['saturation']}
- 明亮度：{profile['brightness']}
- 对比度：{profile['contrast']}

## Color Palette

{bullets(profile['color_palette'])}

## Depth And Space

{bullets(profile['depth_and_space'])}

## Lighting

{bullets(profile['lighting'])}

## Materials

{bullets(profile['materials'])}

## Rendering Traits

{bullets(profile['rendering_traits'])}

## Effects

{bullets(profile['effects'])}

## Composition Tendencies

{bullets(profile['composition_tendencies'])}

## Prompt Keywords

{bullets(profile['prompt_keywords'])}

## Negative Keywords

{bullets(profile['negative_keywords'])}
"""


def render_design_profile_md(profile: dict) -> str:
    def bullets(items: list[str]) -> str:
        if not items:
            return "- 无"
        return "\n".join(f"- {item}" for item in items)

    sections: list[tuple[str, str]] = [
        ("Shape Language", bullets(profile.get("shape_language", []))),
        ("Silhouette And Proportion", bullets(profile.get("silhouette_and_proportion", []))),
        ("Line And Edge Language", bullets(profile.get("line_and_edge_language", []))),
        ("Color Strategy", bullets(profile.get("color_strategy", []))),
        ("Material Language", bullets(profile.get("material_language", []))),
        ("Motif Keywords", bullets(profile.get("motif_keywords", []))),
        ("Prompt Keywords", bullets(profile.get("prompt_keywords", []))),
        ("Negative Keywords", bullets(profile.get("negative_keywords", []))),
    ]
    extra_sections = {
        "character": [
            ("Appearance Traits", bullets(profile.get("appearance_traits", []))),
            ("Body Design", bullets(profile.get("body_design", []))),
            ("Face Design", bullets(profile.get("face_design", []))),
            ("Hair Design", bullets(profile.get("hair_design", []))),
            ("Wardrobe System", bullets(profile.get("wardrobe_system", []))),
            ("Accessory System", bullets(profile.get("accessory_system", []))),
        ],
        "scene": [
            ("Layout Structure", bullets(profile.get("layout_structure", []))),
            ("Set Dressing", bullets(profile.get("set_dressing", []))),
            ("Spatial Rhythm", bullets(profile.get("spatial_rhythm", []))),
            ("Atmosphere Cues", bullets(profile.get("atmosphere_cues", []))),
        ],
        "prop": [
            ("Function And Form", bullets(profile.get("function_and_form", []))),
            ("Construction Logic", bullets(profile.get("construction_logic", []))),
            ("Surface Breakup", bullets(profile.get("surface_breakup", []))),
            ("Scale And Handfeel", bullets(profile.get("scale_and_handfeel", []))),
        ],
        "style": [
            ("Broad Visual Type", f"- {profile.get('broad_visual_type', '未填写')}"),
            ("Audience Gender Tilt", f"- {profile.get('audience_gender_tilt', '未填写')}"),
            ("Story Type Axis", f"- {profile.get('story_type_axis', '未填写')}"),
            ("Custom Story Type Extensions", bullets(profile.get("custom_story_type_extensions", []))),
            ("Unifying Principles", bullets(profile.get("unifying_principles", []))),
            ("Character Design Links", bullets(profile.get("character_design_links", []))),
            ("Scene Design Links", bullets(profile.get("scene_design_links", []))),
            ("Prop Design Links", bullets(profile.get("prop_design_links", []))),
            ("Style Indexes", bullets(profile.get("style_indexes", []))),
        ],
    }[profile["design_type"]]
    rendered_sections = "\n\n".join(f"## {title}\n\n{body}" for title, body in sections + extra_sections)
    return f"""# {profile['style_name']}

类型：`{profile['design_type']}`

## Scope

{profile['design_scope']}

## Summary

{profile['design_summary']}

## Detail Density

{profile['detail_density']}

{rendered_sections}
"""


def render_ratio_confirmation(ratio: str | None) -> str:
    chosen = ratio if ratio else "待用户确认"
    options = ", ".join(VALID_RATIOS)
    return (
        "在开始生图前，必须先确认比例。\n\n"
        f"当前状态：{chosen}\n"
        f"允许比例：{options}\n\n"
        "标准确认话术：\n"
        "请确认这次出图比例，只能选以下之一：16:9、9:16、1:1、4:3、3:4、21:9。\n"
        "你确认后我再开始生图。\n"
    )


def render_preserved_requirements(mode: str, brief: str, existing_prompt: str) -> str:
    lines = [
        "以下内容属于必须保留的具体需求，不得因风格补全而被替换：",
        "",
        brief or "[待填写用户的主体、动作、场景、用途、镜头意图]",
    ]
    if mode == "optimize":
        lines.extend(
            [
                "",
                "现有提示词原文：",
                existing_prompt or "[待填写现有提示词]",
                "",
                "优化要求：只能补全风格层，不改变上述具体需求。",
            ]
        )
    return "\n".join(lines).strip() + "\n"


def summarize_render_profile(profile: dict) -> str:
    return compact_join(
        [
            profile.get("style_summary", ""),
            profile.get("medium", ""),
            compact_join(profile.get("color_palette", [])),
            compact_join(profile.get("lighting", [])),
            compact_join(profile.get("materials", [])),
            compact_join(profile.get("rendering_traits", [])),
            compact_join(profile.get("effects", [])),
            compact_join(profile.get("composition_tendencies", [])),
            compact_join(profile.get("prompt_keywords", [])),
        ]
    )


def summarize_design_profile(profile: dict) -> str:
    shared = [
        profile.get("design_summary", ""),
        compact_join(profile.get("shape_language", [])),
        compact_join(profile.get("silhouette_and_proportion", [])),
        compact_join(profile.get("line_and_edge_language", [])),
        profile.get("detail_density", ""),
        compact_join(profile.get("color_strategy", [])),
        compact_join(profile.get("material_language", [])),
        compact_join(profile.get("motif_keywords", [])),
        compact_join(profile.get("prompt_keywords", [])),
    ]
    per_type = {
        "character": [
            compact_join(profile.get("appearance_traits", [])),
            compact_join(profile.get("body_design", [])),
            compact_join(profile.get("face_design", [])),
            compact_join(profile.get("hair_design", [])),
            compact_join(profile.get("wardrobe_system", [])),
            compact_join(profile.get("accessory_system", [])),
        ],
        "scene": [
            compact_join(profile.get("layout_structure", [])),
            compact_join(profile.get("set_dressing", [])),
            compact_join(profile.get("spatial_rhythm", [])),
            compact_join(profile.get("atmosphere_cues", [])),
        ],
        "prop": [
            compact_join(profile.get("function_and_form", [])),
            compact_join(profile.get("construction_logic", [])),
            compact_join(profile.get("surface_breakup", [])),
            compact_join(profile.get("scale_and_handfeel", [])),
        ],
        "style": [
            profile.get("broad_visual_type", ""),
            profile.get("audience_gender_tilt", ""),
            profile.get("story_type_axis", ""),
            compact_join(profile.get("custom_story_type_extensions", [])),
            compact_join(profile.get("unifying_principles", [])),
            compact_join(profile.get("character_design_links", [])),
            compact_join(profile.get("scene_design_links", [])),
            compact_join(profile.get("prop_design_links", [])),
            compact_join(profile.get("style_indexes", [])),
        ],
    }[profile["design_type"]]
    return compact_join(shared + per_type)


def negative_clause(parts: Iterable[str]) -> str:
    text = compact_join(parts)
    return f", avoiding {text}" if text else ""


def render_prompt_stub(
    opening_text: str,
    style_bits: list[str],
    negative_bits: list[str],
    prompt_family: str,
    ratio: str | None,
    model: str,
) -> str:
    opening = opening_text.strip().rstrip("。.")
    if not opening:
        opening = "[待填写主体、动作、场景、镜头、用途]"
    family_clause = prompt_family_clause(prompt_family)
    ratio_text = ratio_clause(ratio, prompt_family)
    style_clause = compact_join([family_clause] + style_bits)
    sentence = f"{opening}, {model_target_clause(model)}"
    if ratio_text:
        sentence += f", {ratio_text}"
    if style_clause:
        sentence += f", with {style_clause}"
    sentence += (
        ", preserve the user's concrete requirements exactly, and enhance only the design language, "
        "visual style, lighting, color strategy, material read, atmosphere, cinematic depth, and polish"
    )
    sentence += f", {model_guidance_clause(model)}"
    sentence += negative_clause(negative_bits)
    return sentence.strip() + ".\n"


def render_selection_board(
    *,
    mode: str,
    model: str,
    prompt_family: str,
    ratio: str | None,
    render_selection: dict | None,
    design_selections: list[dict],
    taxonomy_snapshot: dict | None = None,
) -> str:
    lines = [
        "# Selection Board",
        "",
        "## Task",
        f"- Mode: `{mode}`",
        f"- Model: `{model}`",
        f"- Prompt family: `{prompt_family}`",
        f"- Ratio: `{ratio or 'pending_confirmation'}`",
        f"- Preferred delivery: `{preferred_delivery(model)}`",
        "",
        "## Render Style",
    ]
    if render_selection:
        lines.extend(
            [
                f"- Category: `{render_selection['category']}`",
                f"- Style: `{render_selection['style_name']}`",
            ]
        )
    else:
        lines.append("- 未选择")
    lines.extend(["", "## Design Styles"])
    if design_selections:
        for item in design_selections:
            lines.append(f"- `{item['design_type']}`: `{item['style_name']}`")
    else:
        lines.append("- 未选择")
    lines.extend(
        [
            "",
            "## Interaction Hints",
            "- 画风与设计风格是两条正交维度，可同时选择。",
            "- 风格设计(`style`)不直接 ingest 图片，而是从已存的角色/场景/道具设计档案抽象出来。",
            "- 若最终模型不是 `gpt-image-2`，默认只输出提示词，不直接在 Codex 出图。",
        ]
    )
    if taxonomy_snapshot:
        lines.extend(
            [
                "",
                "## Style Taxonomy",
                f"- 大的画风类型：{compact_join(taxonomy_snapshot.get('broad_visual_type', []))}",
                f"- 观众性别取向：{compact_join(taxonomy_snapshot.get('audience_gender_tilt', []))}",
                f"- 故事类型取向：{compact_join(taxonomy_snapshot.get('story_type_axis', []))}",
            ]
        )
    return "\n".join(lines).strip() + "\n"


def read_render_profile(project: str, category: str, style: str) -> dict:
    path = render_style_dir(project, category, style) / "profile.json"
    if not path.exists():
        die(f"render profile not found: {path}")
    profile = load_json(str(path))
    require_keys(profile, REQUIRED_RENDER_PROFILE_KEYS)
    return profile


def read_design_profile(project: str, design_type: str, style: str) -> dict:
    path = design_style_dir(project, design_type, style) / "profile.json"
    if not path.exists():
        die(f"design profile not found: {path}")
    profile = load_json(str(path))
    require_keys(profile, DESIGN_REQUIRED_PROFILE_KEYS[design_type])
    return profile


def parse_design_ref(ref: str) -> tuple[str, str]:
    if ":" not in ref:
        die("design-style must use <character|scene|prop|style>:<style_name>")
    design_type, style_name = ref.split(":", 1)
    design_type = design_type.strip().lower()
    style_name = style_name.strip()
    if design_type not in VALID_DESIGN_TYPES:
        die(f"design-style type must be one of: {', '.join(VALID_DESIGN_TYPES)}")
    if not style_name:
        die("design-style is missing style name")
    return design_type, style_name


def excerpt_design_profile(profile: dict) -> dict:
    keys = [
        "style_name",
        "design_type",
        "design_summary",
        "shape_language",
        "silhouette_and_proportion",
        "line_and_edge_language",
        "detail_density",
        "color_strategy",
        "material_language",
        "motif_keywords",
        "prompt_keywords",
        "negative_keywords",
    ]
    design_type = profile["design_type"]
    type_keys = {
        "character": [
            "appearance_traits",
            "body_design",
            "face_design",
            "hair_design",
            "wardrobe_system",
            "accessory_system",
        ],
        "scene": [
            "layout_structure",
            "set_dressing",
            "spatial_rhythm",
            "atmosphere_cues",
        ],
        "prop": [
            "function_and_form",
            "construction_logic",
            "surface_breakup",
            "scale_and_handfeel",
        ],
        "style": [
            "broad_visual_type",
            "audience_gender_tilt",
            "story_type_axis",
            "custom_story_type_extensions",
            "unifying_principles",
            "character_design_links",
            "scene_design_links",
            "prop_design_links",
            "style_indexes",
        ],
    }[design_type]
    return {key: profile.get(key) for key in keys + type_keys}


def cmd_ingest(args: argparse.Namespace) -> None:
    base = render_style_dir(args.project, args.category, args.style)
    ensure_tree(base)
    local_source = copy_or_download_source(args.source, base / "sources", args.media_kind)
    frames: list[str] = []
    if args.media_kind == "video":
        extracted = extract_frames(local_source, base / "frames", args.frame_count)
        frames = [str(path.relative_to(base)) for path in extracted]
    manifest = {
        "archive_system": "render",
        "project": slugify(args.project),
        "style_name": args.style,
        "style_slug": slugify(args.style),
        "category": args.category,
        "media_kind": args.media_kind,
        "source_input": args.source,
        "stored_source": str(local_source.relative_to(base)),
        "frames": frames,
        "created_at": now_iso(),
    }
    write_json(base / "ingest.json", manifest)
    print(base)


def cmd_ingest_design(args: argparse.Namespace) -> None:
    base = design_style_dir(args.project, args.design_type, args.style)
    ensure_tree(base)
    local_source = copy_or_download_source(args.source, base / "sources", args.media_kind)
    frames: list[str] = []
    if args.media_kind == "video":
        extracted = extract_frames(local_source, base / "frames", args.frame_count)
        frames = [str(path.relative_to(base)) for path in extracted]
    manifest = {
        "archive_system": "design",
        "project": slugify(args.project),
        "style_name": args.style,
        "style_slug": slugify(args.style),
        "design_type": args.design_type,
        "media_kind": args.media_kind,
        "source_input": args.source,
        "stored_source": str(local_source.relative_to(base)),
        "frames": frames,
        "created_at": now_iso(),
    }
    write_json(base / "ingest.json", manifest)
    print(base)


def cmd_save_profile(args: argparse.Namespace) -> None:
    base = render_style_dir(args.project, args.category, args.style)
    ensure_tree(base)
    analysis = load_json(args.analysis_file)
    require_keys(analysis, REQUIRED_RENDER_PROFILE_KEYS)
    if analysis["category"] != args.category:
        die(f"analysis category {analysis['category']!r} does not match CLI category {args.category!r}")
    if slugify(analysis["style_name"]) != slugify(args.style):
        die("analysis style_name does not match CLI style")
    profile = dict(analysis)
    profile["updated_at"] = now_iso()
    write_json(base / "profile.json", profile)
    (base / "profile.md").write_text(render_profile_md(profile), encoding="utf-8")
    print(base / "profile.json")


def cmd_save_design_profile(args: argparse.Namespace) -> None:
    base = design_style_dir(args.project, args.design_type, args.style)
    ensure_tree(base)
    analysis = load_json(args.analysis_file)
    required = DESIGN_REQUIRED_PROFILE_KEYS[args.design_type]
    require_keys(analysis, required)
    if analysis["design_type"] != args.design_type:
        die(f"analysis design_type {analysis['design_type']!r} does not match CLI design_type {args.design_type!r}")
    if slugify(analysis["style_name"]) != slugify(args.style):
        die("analysis style_name does not match CLI style")
    if args.design_type == "style":
        validate_taxonomy_value("broad_visual_type", analysis.get("broad_visual_type"), allow_empty=False)
        validate_taxonomy_value("audience_gender_tilt", analysis.get("audience_gender_tilt"), allow_empty=False)
        validate_taxonomy_value("story_type_axis", analysis.get("story_type_axis"), allow_empty=False)
    profile = dict(analysis)
    profile["updated_at"] = now_iso()
    write_json(base / "profile.json", profile)
    (base / "profile.md").write_text(render_design_profile_md(profile), encoding="utf-8")
    print(base / "profile.json")


def cmd_scaffold_profile(args: argparse.Namespace) -> None:
    base = render_style_dir(args.project, args.category, args.style)
    ensure_tree(base)
    out_path = Path(args.out).expanduser().resolve() if args.out else base / "profile.template.json"
    if out_path.exists() and not args.force:
        die(f"output already exists: {out_path} (use --force to overwrite)")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    write_json(out_path, render_profile_template(args.style, args.category))
    print(out_path)


def cmd_scaffold_design_profile(args: argparse.Namespace) -> None:
    base = design_style_dir(args.project, args.design_type, args.style)
    ensure_tree(base)
    out_path = Path(args.out).expanduser().resolve() if args.out else base / "profile.template.json"
    if out_path.exists() and not args.force:
        die(f"output already exists: {out_path} (use --force to overwrite)")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    write_json(out_path, design_profile_template(args.style, args.design_type))
    print(out_path)


def cmd_build_style_design(args: argparse.Namespace) -> None:
    base = design_style_dir(args.project, "style", args.style)
    ensure_tree(base)
    validate_taxonomy_value("broad_visual_type", args.broad_visual_type, allow_empty=False)
    validate_taxonomy_value("audience_gender_tilt", args.audience_gender_tilt, allow_empty=False)
    validate_taxonomy_value("story_type_axis", args.story_type_axis, allow_empty=False)
    sources = {
        "character": args.character_style or [],
        "scene": args.scene_style or [],
        "prop": args.prop_style or [],
    }
    if not any(sources.values()):
        die("build-style-design requires at least one --character-style, --scene-style, or --prop-style")
    bundle = {
        "project": slugify(args.project),
        "style_name": args.style,
        "design_type": "style",
        "created_at": now_iso(),
        "taxonomy": {
            "broad_visual_type": args.broad_visual_type,
            "audience_gender_tilt": args.audience_gender_tilt,
            "story_type_axis": args.story_type_axis,
            "custom_story_type_extensions": args.custom_story_type or [],
        },
        "sources": {},
    }
    for design_type, style_names in sources.items():
        entries = []
        for style_name in style_names:
            profile = read_design_profile(args.project, design_type, style_name)
            entry = excerpt_design_profile(profile)
            entry["source_path"] = str(
                (design_style_dir(args.project, design_type, style_name) / "profile.json").relative_to(base)
            )
            entries.append(entry)
        bundle["sources"][design_type] = entries
    write_json(base / "source_bundle.json", bundle)

    template_path = base / "profile.template.json"
    template = design_profile_template(args.style, "style")
    template["broad_visual_type"] = args.broad_visual_type
    template["audience_gender_tilt"] = args.audience_gender_tilt
    template["story_type_axis"] = args.story_type_axis
    template["custom_story_type_extensions"] = args.custom_story_type or []
    template["character_design_links"] = [style for style in sources["character"]]
    template["scene_design_links"] = [style for style in sources["scene"]]
    template["prop_design_links"] = [style for style in sources["prop"]]
    if not template_path.exists() or args.force_template:
        write_json(template_path, template)
    print(base)


def cmd_scaffold_prompt(args: argparse.Namespace) -> None:
    base = render_style_dir(args.project, args.category, args.style)
    ensure_tree(base)
    profile = read_render_profile(args.project, args.category, args.style)
    brief_text = read_text(args.brief_file)
    existing_prompt = read_text(args.existing_prompt_file)
    prompt_family = args.prompt_family or infer_prompt_family(args.category)
    run_dir = allocate_run_dir(base, "-draft")
    ratio_status = "confirmed" if args.ratio else "pending_confirmation"
    packet = {
        "project": slugify(args.project),
        "archive_system": "render",
        "category": args.category,
        "style_name": args.style,
        "mode": args.mode,
        "prompt_family": prompt_family,
        "target_model": args.model,
        "preferred_delivery": preferred_delivery(args.model),
        "created_at": now_iso(),
        "ratio_status": ratio_status,
        "ratio": args.ratio,
        "allowed_ratios": list(VALID_RATIOS),
        "profile_path": str((base / "profile.json").relative_to(base)),
        "output_files": list(PROMPT_OUTPUT_FILES),
    }
    if brief_text:
        packet["user_brief"] = brief_text
    if existing_prompt:
        packet["existing_prompt"] = existing_prompt
    write_json(run_dir / "prompt_packet.json", packet)
    (run_dir / "ratio_confirmation.txt").write_text(render_ratio_confirmation(args.ratio), encoding="utf-8")
    (run_dir / "preserved_requirements.txt").write_text(
        render_preserved_requirements(args.mode, brief_text, existing_prompt),
        encoding="utf-8",
    )
    (run_dir / "selection_board.md").write_text(
        render_selection_board(
            mode=args.mode,
            model=args.model,
            prompt_family=prompt_family,
            ratio=args.ratio,
            render_selection={"category": args.category, "style_name": args.style},
            design_selections=[],
            taxonomy_snapshot=None,
        ),
        encoding="utf-8",
    )
    opening = existing_prompt if args.mode == "optimize" and existing_prompt else brief_text
    style_bits = [summarize_render_profile(profile)]
    negative_bits = profile.get("negative_keywords", [])
    (run_dir / "full_prompt.txt").write_text(
        render_prompt_stub(opening, style_bits, negative_bits, prompt_family, args.ratio, args.model),
        encoding="utf-8",
    )
    print(run_dir)


def cmd_scaffold_combo_prompt(args: argparse.Namespace) -> None:
    if not args.render_style and not args.design_style:
        die("scaffold-combo-prompt requires at least one render style or design style")
    render_profile = None
    render_selection = None
    style_bits: list[str] = []
    negative_bits: list[str] = []
    if args.render_style:
        if not args.render_category:
            die("--render-category is required when --render-style is provided")
        render_profile = read_render_profile(args.project, args.render_category, args.render_style)
        render_selection = {"category": args.render_category, "style_name": args.render_style}
        style_bits.append(summarize_render_profile(render_profile))
        negative_bits.extend(render_profile.get("negative_keywords", []))

    design_profiles: list[dict] = []
    design_selections: list[dict] = []
    taxonomy_snapshot = None
    for ref in args.design_style or []:
        design_type, style_name = parse_design_ref(ref)
        profile = read_design_profile(args.project, design_type, style_name)
        design_profiles.append(profile)
        design_selections.append({"design_type": design_type, "style_name": style_name})
        if design_type == "style":
            taxonomy_snapshot = {
                "broad_visual_type": taxonomy_values("broad_visual_type"),
                "audience_gender_tilt": taxonomy_values("audience_gender_tilt"),
                "story_type_axis": taxonomy_values("story_type_axis"),
            }
        style_bits.append(summarize_design_profile(profile))
        negative_bits.extend(profile.get("negative_keywords", []))

    prompt_family = args.prompt_family or infer_combo_prompt_family(args.render_category, design_profiles)
    brief_text = read_text(args.brief_file)
    existing_prompt = read_text(args.existing_prompt_file)
    run_dir = allocate_composition_run_dir(args.project, "-draft")
    ratio_status = "confirmed" if args.ratio else "pending_confirmation"
    packet = {
        "project": slugify(args.project),
        "archive_system": "composition",
        "mode": args.mode,
        "prompt_family": prompt_family,
        "target_model": args.model,
        "preferred_delivery": preferred_delivery(args.model),
        "created_at": now_iso(),
        "ratio_status": ratio_status,
        "ratio": args.ratio,
        "allowed_ratios": list(VALID_RATIOS),
        "render_style": render_selection,
        "design_styles": design_selections,
        "output_files": list(PROMPT_OUTPUT_FILES),
    }
    if brief_text:
        packet["user_brief"] = brief_text
    if existing_prompt:
        packet["existing_prompt"] = existing_prompt
    write_json(run_dir / "prompt_packet.json", packet)
    (run_dir / "ratio_confirmation.txt").write_text(render_ratio_confirmation(args.ratio), encoding="utf-8")
    (run_dir / "preserved_requirements.txt").write_text(
        render_preserved_requirements(args.mode, brief_text, existing_prompt),
        encoding="utf-8",
    )
    (run_dir / "selection_board.md").write_text(
        render_selection_board(
            mode=args.mode,
            model=args.model,
            prompt_family=prompt_family,
            ratio=args.ratio,
            render_selection=render_selection,
            design_selections=design_selections,
            taxonomy_snapshot=taxonomy_snapshot,
        ),
        encoding="utf-8",
    )
    opening = existing_prompt if args.mode == "optimize" and existing_prompt else brief_text
    (run_dir / "full_prompt.txt").write_text(
        render_prompt_stub(opening, style_bits, negative_bits, prompt_family, args.ratio, args.model),
        encoding="utf-8",
    )
    print(run_dir)


def cmd_archive_prompt(args: argparse.Namespace) -> None:
    base = render_style_dir(args.project, args.category, args.style)
    ensure_tree(base)
    profile_path = base / "profile.json"
    if not profile_path.exists():
        die(f"profile not found: {profile_path}")
    prompt_text = Path(args.prompt_file).expanduser().read_text(encoding="utf-8").strip()
    negative_text = ""
    if args.negative_file:
        negative_text = Path(args.negative_file).expanduser().read_text(encoding="utf-8").strip()
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    run_dir = base / "prompt_runs" / timestamp
    run_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "project": slugify(args.project),
        "category": args.category,
        "style_name": args.style,
        "ratio": args.ratio,
        "mode": args.mode,
        "target_model": args.model,
        "created_at": now_iso(),
        "prompt_file": "prompt.txt",
        "negative_file": "negative.txt" if negative_text else None,
    }
    write_json(run_dir / "run.json", payload)
    (run_dir / "prompt.txt").write_text(prompt_text + "\n", encoding="utf-8")
    if negative_text:
        (run_dir / "negative.txt").write_text(negative_text + "\n", encoding="utf-8")
    print(run_dir)


def cmd_taxonomy_list(_: argparse.Namespace) -> None:
    registry = load_taxonomy_registry()
    print(json.dumps(registry, ensure_ascii=False, indent=2))


def cmd_taxonomy_add(args: argparse.Namespace) -> None:
    registry = load_taxonomy_registry()
    axis_bucket = registry["axes"][args.axis]
    values = axis_bucket["values"]
    if args.value in values:
        print(TAXONOMY_REGISTRY_PATH)
        return
    values.append(args.value)
    registry["updated_at"] = now_iso()
    write_json(TAXONOMY_REGISTRY_PATH, registry)
    print(TAXONOMY_REGISTRY_PATH)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Manage render-style and design-style archive projects.")
    sub = parser.add_subparsers(dest="command", required=True)

    ingest = sub.add_parser("ingest", help="Create archive folders and ingest a render-style source image/video.")
    ingest.add_argument("--project", required=True)
    ingest.add_argument("--category", required=True, choices=VALID_RENDER_CATEGORIES)
    ingest.add_argument("--style", required=True)
    ingest.add_argument("--source", required=True)
    ingest.add_argument("--media-kind", required=True, choices=VALID_MEDIA_KINDS)
    ingest.add_argument("--frame-count", type=int, default=6)
    ingest.set_defaults(func=cmd_ingest)

    ingest_design = sub.add_parser("ingest-design", help="Create archive folders and ingest a design-style source image/video.")
    ingest_design.add_argument("--project", required=True)
    ingest_design.add_argument("--design-type", required=True, choices=INGESTABLE_DESIGN_TYPES)
    ingest_design.add_argument("--style", required=True)
    ingest_design.add_argument("--source", required=True)
    ingest_design.add_argument("--media-kind", required=True, choices=VALID_MEDIA_KINDS)
    ingest_design.add_argument("--frame-count", type=int, default=6)
    ingest_design.set_defaults(func=cmd_ingest_design)

    save_profile = sub.add_parser("save-profile", help="Validate and store a render-style profile JSON.")
    save_profile.add_argument("--project", required=True)
    save_profile.add_argument("--category", required=True, choices=VALID_RENDER_CATEGORIES)
    save_profile.add_argument("--style", required=True)
    save_profile.add_argument("--analysis-file", required=True)
    save_profile.set_defaults(func=cmd_save_profile)

    save_design_profile = sub.add_parser("save-design-profile", help="Validate and store a design-style profile JSON.")
    save_design_profile.add_argument("--project", required=True)
    save_design_profile.add_argument("--design-type", required=True, choices=VALID_DESIGN_TYPES)
    save_design_profile.add_argument("--style", required=True)
    save_design_profile.add_argument("--analysis-file", required=True)
    save_design_profile.set_defaults(func=cmd_save_design_profile)

    scaffold_profile = sub.add_parser("scaffold-profile", help="Create a render-style profile JSON template for manual analysis.")
    scaffold_profile.add_argument("--project", required=True)
    scaffold_profile.add_argument("--category", required=True, choices=VALID_RENDER_CATEGORIES)
    scaffold_profile.add_argument("--style", required=True)
    scaffold_profile.add_argument("--out")
    scaffold_profile.add_argument("--force", action="store_true")
    scaffold_profile.set_defaults(func=cmd_scaffold_profile)

    scaffold_design_profile = sub.add_parser("scaffold-design-profile", help="Create a design-style profile JSON template for manual analysis.")
    scaffold_design_profile.add_argument("--project", required=True)
    scaffold_design_profile.add_argument("--design-type", required=True, choices=VALID_DESIGN_TYPES)
    scaffold_design_profile.add_argument("--style", required=True)
    scaffold_design_profile.add_argument("--out")
    scaffold_design_profile.add_argument("--force", action="store_true")
    scaffold_design_profile.set_defaults(func=cmd_scaffold_design_profile)

    build_style_design = sub.add_parser("build-style-design", help="Bundle existing character/scene/prop design profiles into a style-design synthesis workspace.")
    build_style_design.add_argument("--project", required=True)
    build_style_design.add_argument("--style", required=True)
    build_style_design.add_argument("--character-style", action="append")
    build_style_design.add_argument("--scene-style", action="append")
    build_style_design.add_argument("--prop-style", action="append")
    build_style_design.add_argument("--broad-visual-type", required=True)
    build_style_design.add_argument("--audience-gender-tilt", required=True)
    build_style_design.add_argument("--story-type-axis", required=True)
    build_style_design.add_argument("--custom-story-type", action="append")
    build_style_design.add_argument("--force-template", action="store_true")
    build_style_design.set_defaults(func=cmd_build_style_design)

    taxonomy_list = sub.add_parser("taxonomy-list", help="Print the persisted style-design taxonomy registry.")
    taxonomy_list.set_defaults(func=cmd_taxonomy_list)

    taxonomy_add = sub.add_parser("taxonomy-add", help="Append a new taxonomy value to the persisted registry.")
    taxonomy_add.add_argument("--axis", required=True, choices=sorted(TAXONOMY_AXIS_SPECS))
    taxonomy_add.add_argument("--value", required=True)
    taxonomy_add.set_defaults(func=cmd_taxonomy_add)

    scaffold_prompt = sub.add_parser("scaffold-prompt", help="Create a prompt output packet from an existing render-style profile.")
    scaffold_prompt.add_argument("--project", required=True)
    scaffold_prompt.add_argument("--category", required=True, choices=VALID_RENDER_CATEGORIES)
    scaffold_prompt.add_argument("--style", required=True)
    scaffold_prompt.add_argument("--mode", required=True, choices=["from-scratch", "optimize"])
    scaffold_prompt.add_argument("--prompt-family", choices=VALID_PROMPT_FAMILIES)
    scaffold_prompt.add_argument("--brief-file")
    scaffold_prompt.add_argument("--existing-prompt-file")
    scaffold_prompt.add_argument("--ratio", choices=VALID_RATIOS)
    scaffold_prompt.add_argument("--model", choices=VALID_MODELS, default="gpt-image-2")
    scaffold_prompt.set_defaults(func=cmd_scaffold_prompt)

    scaffold_combo_prompt = sub.add_parser("scaffold-combo-prompt", help="Create a combined prompt packet from render-style and design-style profiles.")
    scaffold_combo_prompt.add_argument("--project", required=True)
    scaffold_combo_prompt.add_argument("--mode", required=True, choices=["from-scratch", "optimize"])
    scaffold_combo_prompt.add_argument("--render-category", choices=VALID_RENDER_CATEGORIES)
    scaffold_combo_prompt.add_argument("--render-style")
    scaffold_combo_prompt.add_argument("--design-style", action="append")
    scaffold_combo_prompt.add_argument("--prompt-family", choices=VALID_PROMPT_FAMILIES)
    scaffold_combo_prompt.add_argument("--brief-file")
    scaffold_combo_prompt.add_argument("--existing-prompt-file")
    scaffold_combo_prompt.add_argument("--ratio", choices=VALID_RATIOS)
    scaffold_combo_prompt.add_argument("--model", choices=VALID_MODELS, default="gpt-image-2")
    scaffold_combo_prompt.set_defaults(func=cmd_scaffold_combo_prompt)

    archive_prompt = sub.add_parser("archive-prompt", help="Save a prompt run for a stored render-style profile.")
    archive_prompt.add_argument("--project", required=True)
    archive_prompt.add_argument("--category", required=True, choices=VALID_RENDER_CATEGORIES)
    archive_prompt.add_argument("--style", required=True)
    archive_prompt.add_argument("--ratio", required=True, choices=VALID_RATIOS)
    archive_prompt.add_argument("--mode", required=True, choices=["from-scratch", "optimize"])
    archive_prompt.add_argument("--prompt-file", required=True)
    archive_prompt.add_argument("--negative-file")
    archive_prompt.add_argument("--model", choices=VALID_MODELS, default="gpt-image-2")
    archive_prompt.set_defaults(func=cmd_archive_prompt)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
