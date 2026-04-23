#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import shutil
import tempfile
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from release_support import find_repo_root, github_release_info, github_repo_url, parse_github_repo


REPO_ROOT = Path(__file__).resolve().parents[1]
VERSION = (REPO_ROOT / "VERSION").read_text(encoding="utf-8").strip() if (REPO_ROOT / "VERSION").exists() else "0.0.0"
SKILL_DIRS = ("fengge-tiqu", "img", "media-style-archive", "tu")
PLUGIN_NAME = "style-extraction-suite"
PLUGIN_SOURCE = REPO_ROOT / "plugins" / PLUGIN_NAME
SUPPORT_DIR = PLUGIN_NAME
MANIFEST_NAME = f".{PLUGIN_NAME}-install.json"


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def ensure_json_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def write_json(path: Path, data: dict) -> None:
    ensure_json_parent(path)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def copy_tree(src: Path, dst: Path) -> None:
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)


def copy_file(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


def require_local_payload(source_root: Path) -> None:
    missing = [skill for skill in SKILL_DIRS if not (source_root / skill).exists()]
    if missing:
        joined = ", ".join(missing)
        raise SystemExit(f"Local install payload is incomplete under {source_root}. Missing: {joined}. Use the upgrade command from an installed support bundle instead.")


def repo_url_and_slug(args: argparse.Namespace, existing_manifest: dict | None = None) -> tuple[str | None, str | None]:
    existing_manifest = existing_manifest or {}
    repo_slug = parse_github_repo(getattr(args, "repo", None)) or parse_github_repo(existing_manifest.get("github_repo"))
    repo_url = getattr(args, "repo_url", None) or existing_manifest.get("repo_url")
    if not repo_url and repo_slug:
        repo_url = github_repo_url(repo_slug)
    if not repo_slug and repo_url:
        repo_slug = parse_github_repo(repo_url)
    return repo_url, repo_slug


def support_root_for(tool: str, args: argparse.Namespace) -> Path:
    if tool == "codex":
        return Path(args.codex_home).expanduser().resolve() / SUPPORT_DIR
    if tool == "claude-code":
        return Path(args.claude_home).expanduser().resolve() / SUPPORT_DIR
    if tool == "workbuddy":
        return Path(args.workbuddy_home).expanduser().resolve() / SUPPORT_DIR
    raise SystemExit(f"Unknown tool: {tool}")


def install_support_bundle(source_root: Path, support_root: Path, tool: str, repo_url: str | None, repo_slug: str | None) -> Path:
    support_root.mkdir(parents=True, exist_ok=True)
    copy_tree(source_root / "scripts", support_root / "scripts")
    copy_file(source_root / "VERSION", support_root / "VERSION")
    copy_file(source_root / "README.md", support_root / "README.md")
    config = {
        "tool": tool,
        "version": (source_root / "VERSION").read_text(encoding="utf-8").strip(),
        "repo_url": repo_url,
        "github_repo": repo_slug,
        "installed_at": now_iso(),
    }
    write_json(support_root / "config.json", config)
    return support_root


def install_skills(target_root: Path, source_root: Path) -> list[str]:
    installed: list[str] = []
    target_root.mkdir(parents=True, exist_ok=True)
    for skill in SKILL_DIRS:
        src = source_root / skill
        dst = target_root / skill
        copy_tree(src, dst)
        installed.append(skill)
    return installed


def update_codex_marketplace(marketplace_path: Path, plugin_name: str) -> None:
    if marketplace_path.exists():
        payload = read_json(marketplace_path)
    else:
        payload = {
            "name": "yuren-team-plugins",
            "interface": {"displayName": "Yuren Team Plugins"},
            "plugins": [],
        }
    plugins = payload.setdefault("plugins", [])
    entry = {
        "name": plugin_name,
        "source": {
            "source": "local",
            "path": f"./plugins/{plugin_name}",
        },
        "policy": {
            "installation": "AVAILABLE",
            "authentication": "ON_INSTALL",
        },
        "category": "Creative",
    }
    replaced = False
    for index, existing in enumerate(plugins):
        if existing.get("name") == plugin_name:
            plugins[index] = entry
            replaced = True
            break
    if not replaced:
        plugins.append(entry)
    write_json(marketplace_path, payload)


def manifest_path_for(tool: str, args: argparse.Namespace) -> Path:
    if tool == "codex":
        return Path(args.codex_home).expanduser().resolve() / "skills" / MANIFEST_NAME
    if tool == "claude-code":
        return Path(args.claude_home).expanduser().resolve() / "skills" / MANIFEST_NAME
    if tool == "workbuddy":
        return Path(args.workbuddy_home).expanduser().resolve() / "skills" / MANIFEST_NAME
    raise SystemExit(f"Unknown tool: {tool}")


def build_manifest(tool: str, version: str, source_root: Path, installed_skills: list[str], repo_url: str | None, repo_slug: str | None, support_root: Path, extra: dict | None = None) -> dict:
    manifest = {
        "tool": tool,
        "version": version,
        "repo_root": str(source_root),
        "installed_at": now_iso(),
        "skills": installed_skills,
        "repo_url": repo_url,
        "github_repo": repo_slug,
        "support_root": str(support_root),
    }
    if extra:
        manifest.update(extra)
    return manifest


def install_codex(args: argparse.Namespace, source_root: Path) -> None:
    codex_home = Path(args.codex_home).expanduser().resolve()
    agents_home = Path(args.agents_home).expanduser().resolve()
    plugin_root = Path(args.plugin_root).expanduser().resolve()
    existing_manifest = read_json(manifest_path_for("codex", args)) if manifest_path_for("codex", args).exists() else None
    repo_url, repo_slug = repo_url_and_slug(args, existing_manifest)
    version = (source_root / "VERSION").read_text(encoding="utf-8").strip()

    installed_skills = install_skills(codex_home / "skills", source_root)

    plugin_dst = plugin_root / PLUGIN_NAME
    copy_tree(source_root / "plugins" / PLUGIN_NAME, plugin_dst)

    marketplace_path = agents_home / "plugins" / "marketplace.json"
    update_codex_marketplace(marketplace_path, PLUGIN_NAME)
    support_root = install_support_bundle(source_root, support_root_for("codex", args), "codex", repo_url, repo_slug)

    manifest = build_manifest(
        "codex",
        version,
        source_root,
        installed_skills,
        repo_url,
        repo_slug,
        support_root,
        extra={
            "plugin_path": str(plugin_dst),
            "marketplace_path": str(marketplace_path),
        },
    )
    write_json(manifest_path_for("codex", args), manifest)

    print(f"codex skills: {codex_home / 'skills'}")
    print(f"codex plugin: {plugin_dst}")
    print(f"codex marketplace: {marketplace_path}")
    print(f"codex support: {support_root}")


def install_claude(args: argparse.Namespace, source_root: Path) -> None:
    claude_home = Path(args.claude_home).expanduser().resolve()
    existing_manifest = read_json(manifest_path_for("claude-code", args)) if manifest_path_for("claude-code", args).exists() else None
    repo_url, repo_slug = repo_url_and_slug(args, existing_manifest)
    version = (source_root / "VERSION").read_text(encoding="utf-8").strip()
    skills_root = claude_home / "skills"
    installed_skills = install_skills(skills_root, source_root)
    support_root = install_support_bundle(source_root, support_root_for("claude-code", args), "claude-code", repo_url, repo_slug)

    manifest = build_manifest("claude-code", version, source_root, installed_skills, repo_url, repo_slug, support_root)
    write_json(manifest_path_for("claude-code", args), manifest)

    print(f"claude skills: {skills_root}")
    print(f"claude support: {support_root}")


def install_workbuddy(args: argparse.Namespace, source_root: Path) -> None:
    workbuddy_home = Path(args.workbuddy_home).expanduser().resolve()
    existing_manifest = read_json(manifest_path_for("workbuddy", args)) if manifest_path_for("workbuddy", args).exists() else None
    repo_url, repo_slug = repo_url_and_slug(args, existing_manifest)
    version = (source_root / "VERSION").read_text(encoding="utf-8").strip()
    skills_root = workbuddy_home / "skills"
    installed_skills = install_skills(skills_root, source_root)
    support_root = install_support_bundle(source_root, support_root_for("workbuddy", args), "workbuddy", repo_url, repo_slug)

    manifest = build_manifest("workbuddy", version, source_root, installed_skills, repo_url, repo_slug, support_root)
    write_json(manifest_path_for("workbuddy", args), manifest)

    print(f"workbuddy skills: {skills_root}")
    print(f"workbuddy support: {support_root}")


def install_targets(args: argparse.Namespace, source_root: Path) -> None:
    if args.target in {"codex", "all"}:
        install_codex(args, source_root)
    if args.target in {"claude", "all"}:
        install_claude(args, source_root)
    if args.target in {"workbuddy", "all"}:
        install_workbuddy(args, source_root)


def resolve_manifest_for_upgrade(args: argparse.Namespace) -> dict | None:
    target_map = {
        "codex": "codex",
        "claude": "claude-code",
        "workbuddy": "workbuddy",
    }
    tool = target_map.get(args.target)
    if not tool:
        return None
    path = manifest_path_for(tool, args)
    return read_json(path) if path.exists() else None


def download_repo_archive(archive_url: str, temp_root: Path) -> Path:
    headers = {"User-Agent": "style-extraction-suite-upgrader"}
    request = urllib.request.Request(archive_url, headers=headers)
    archive_path = temp_root / "repo.zip"
    with urllib.request.urlopen(request) as response:
        archive_path.write_bytes(response.read())
    extract_root = temp_root / "extract"
    extract_root.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive_path) as zf:
        zf.extractall(extract_root)
    return find_repo_root(extract_root)


def resolve_upgrade_source(args: argparse.Namespace) -> tuple[Path, str]:
    if args.source_dir:
        source_root = Path(args.source_dir).expanduser().resolve()
        version = (source_root / "VERSION").read_text(encoding="utf-8").strip()
        return source_root, version

    existing_manifest = resolve_manifest_for_upgrade(args)
    repo_url, repo_slug = repo_url_and_slug(args, existing_manifest)
    if not repo_slug:
        raise SystemExit("Upgrade requires --repo owner/name, --repo-url https://github.com/owner/name, or an existing install manifest with repository info.")

    release = github_release_info(repo_slug, getattr(args, "ref", None))
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_root = Path(temp_dir)
        source_root = download_repo_archive(release["archive_url"], temp_root)
        staged_root = Path(tempfile.mkdtemp(prefix="style-extraction-suite-upgrade-"))
        copy_tree(source_root, staged_root)
    return staged_root, (staged_root / "VERSION").read_text(encoding="utf-8").strip()


def perform_upgrade(args: argparse.Namespace) -> None:
    source_root, version = resolve_upgrade_source(args)
    try:
        require_local_payload(source_root)
        install_targets(args, source_root)
        print(f"upgraded to: {version}")
    finally:
        if args.source_dir is None and source_root.exists():
            shutil.rmtree(source_root, ignore_errors=True)


def add_common_location_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--codex-home", default="~/.codex-home")
    parser.add_argument("--claude-home", default="~/.claude")
    parser.add_argument("--workbuddy-home", default="~/.workbuddy")
    parser.add_argument("--agents-home", default="~/.agents")
    parser.add_argument("--plugin-root", default="~/plugins")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Install and upgrade Style Extraction Suite across Codex, Claude Code, and WorkBuddy.")
    sub = parser.add_subparsers(dest="command", required=True)

    install = sub.add_parser("install", help="Install skills/plugin from the current local repo.")
    install.add_argument("--target", required=True, choices=["codex", "claude", "workbuddy", "all"])
    add_common_location_args(install)
    install.add_argument("--repo", help="GitHub repo in owner/name form, stored for future update checks")
    install.add_argument("--repo-url", help="GitHub repo URL, stored for future update checks")

    upgrade = sub.add_parser("upgrade", help="Upgrade an installed target from GitHub or a local source directory.")
    upgrade.add_argument("--target", required=True, choices=["codex", "claude", "workbuddy", "all"])
    add_common_location_args(upgrade)
    upgrade.add_argument("--repo", help="GitHub repo in owner/name form")
    upgrade.add_argument("--repo-url", help="GitHub repo URL")
    upgrade.add_argument("--ref", help="Specific git tag/ref to upgrade to")
    upgrade.add_argument("--source-dir", help="Local extracted source directory, mainly for tests")

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    if args.command == "install":
        require_local_payload(REPO_ROOT)
        install_targets(args, REPO_ROOT)
    if args.command == "upgrade":
        perform_upgrade(args)


if __name__ == "__main__":
    main()
