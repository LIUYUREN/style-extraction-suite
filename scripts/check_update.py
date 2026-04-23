#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from release_support import github_latest_release_info, normalize_version, parse_github_repo


REPO_ROOT = Path(__file__).resolve().parents[1]
LOCAL_VERSION = (REPO_ROOT / "VERSION").read_text(encoding="utf-8").strip() if (REPO_ROOT / "VERSION").exists() else "0.0.0"
PLUGIN_NAME = "style-extraction-suite"
MANIFEST_NAME = f".{PLUGIN_NAME}-install.json"


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def iso_to_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def manifest_path_for_target(target: str, args: argparse.Namespace) -> Path:
    if target == "codex":
        return Path(args.codex_home).expanduser().resolve() / "skills" / MANIFEST_NAME
    if target == "claude":
        return Path(args.claude_home).expanduser().resolve() / "skills" / MANIFEST_NAME
    if target == "workbuddy":
        return Path(args.workbuddy_home).expanduser().resolve() / "skills" / MANIFEST_NAME
    raise SystemExit(f"Unsupported target: {target}")


def support_root_for_target(target: str, args: argparse.Namespace) -> Path:
    if target == "codex":
        return Path(args.codex_home).expanduser().resolve() / PLUGIN_NAME
    if target == "claude":
        return Path(args.claude_home).expanduser().resolve() / PLUGIN_NAME
    if target == "workbuddy":
        return Path(args.workbuddy_home).expanduser().resolve() / PLUGIN_NAME
    raise SystemExit(f"Unsupported target: {target}")


def load_manifest(args: argparse.Namespace) -> dict:
    if args.manifest:
        path = Path(args.manifest).expanduser().resolve()
    elif args.target:
        path = manifest_path_for_target(args.target, args)
    else:
        return {}
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def determine_local_version(args: argparse.Namespace, manifest: dict) -> str:
    if args.local_version:
        return args.local_version
    if manifest.get("version"):
        return str(manifest["version"])
    return LOCAL_VERSION


def determine_repo(args: argparse.Namespace, manifest: dict) -> str | None:
    explicit = parse_github_repo(args.repo) or parse_github_repo(args.repo_url)
    if explicit:
        return explicit
    repo = parse_github_repo(manifest.get("github_repo")) or parse_github_repo(manifest.get("repo_url"))
    return repo


def determine_state_path(args: argparse.Namespace, target: str | None) -> Path:
    if args.state_file:
        return Path(args.state_file).expanduser().resolve()
    if target:
        return support_root_for_target(target, args) / "state" / "update-check.json"
    return REPO_ROOT / ".update-check.json"


def load_state(path: Path) -> dict:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def write_state(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def check_status(args: argparse.Namespace) -> dict:
    manifest = load_manifest(args)
    local_version = determine_local_version(args, manifest)
    repo = determine_repo(args, manifest)
    if not repo and not args.remote_version:
        return {
            "status": "repo_unknown",
            "local": local_version,
            "remote": None,
            "repo": None,
            "upgrade_command": None,
        }

    remote = args.remote_version
    if not remote:
        release = github_latest_release_info(repo)
        remote = release["version"]

    local_norm = normalize_version(local_version)
    remote_norm = normalize_version(remote)
    if remote_norm > local_norm:
        status = "update_available"
    elif remote_norm == local_norm:
        status = "up_to_date"
    else:
        status = "local_ahead"

    upgrade_command = None
    if args.target in {"codex", "claude", "workbuddy"}:
        support_root = support_root_for_target(args.target, args)
        upgrade_command = f"python3 {support_root / 'scripts' / 'install.py'} upgrade --target {args.target}"
        if repo:
            upgrade_command += f" --repo {repo}"

    return {
        "status": status,
        "local": local_version,
        "remote": remote,
        "repo": repo,
        "upgrade_command": upgrade_command,
    }


def print_status(payload: dict) -> None:
    print(f"local: {payload['local']}")
    print(f"remote: {payload['remote']}")
    print(f"repo: {payload['repo']}")
    print(f"status: {payload['status']}")
    if payload.get("upgrade_command"):
        print(f"upgrade_command: {payload['upgrade_command']}")


def maybe_notify(args: argparse.Namespace) -> None:
    payload = check_status(args)
    if payload["status"] != "update_available":
        state_path = determine_state_path(args, args.target)
        write_state(
            state_path,
            {
                "last_checked_at": now_utc().isoformat(),
                "last_status": payload["status"],
                "last_local": payload["local"],
                "last_remote": payload["remote"],
            },
        )
        return

    state_path = determine_state_path(args, args.target)
    state = load_state(state_path)
    last_checked_at = iso_to_dt(state.get("last_checked_at"))
    interval = timedelta(hours=args.interval_hours)
    same_remote = state.get("last_remote") == payload["remote"]
    same_local = state.get("last_local") == payload["local"]
    if last_checked_at and now_utc() - last_checked_at < interval and same_remote and same_local:
        return

    write_state(
        state_path,
        {
            "last_checked_at": now_utc().isoformat(),
            "last_status": payload["status"],
            "last_local": payload["local"],
            "last_remote": payload["remote"],
        },
    )
    print_status(payload)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Check for newer GitHub releases and optionally emit throttled update prompts.")
    sub = parser.add_subparsers(dest="command")

    common_parsers: list[argparse.ArgumentParser] = []
    for name in ("status", "maybe-notify"):
        child = sub.add_parser(name, help="Check update status" if name == "status" else "Only print when a fresh update prompt is needed")
        child.add_argument("--target", choices=["codex", "claude", "workbuddy"])
        child.add_argument("--manifest", help="Explicit install manifest path")
        child.add_argument("--repo", help="GitHub repo in owner/name form")
        child.add_argument("--repo-url", help="GitHub repo URL")
        child.add_argument("--local-version", help="Override local version")
        child.add_argument("--remote-version", help="Override remote version, mainly for tests")
        child.add_argument("--state-file", help="Explicit update-state file path")
        child.add_argument("--codex-home", default="~/.codex-home")
        child.add_argument("--claude-home", default="~/.claude")
        child.add_argument("--workbuddy-home", default="~/.workbuddy")
        child.add_argument("--interval-hours", type=int, default=24)
        common_parsers.append(child)

    parser.set_defaults(command="status")
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    if args.command == "maybe-notify":
        maybe_notify(args)
        return
    payload = check_status(args)
    print_status(payload)


if __name__ == "__main__":
    main()
