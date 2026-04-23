#!/usr/bin/env python3
from __future__ import annotations

import json
import re
import urllib.request
from pathlib import Path
from typing import Any


def normalize_version(version: str) -> tuple[int, ...]:
    cleaned = version.strip()
    if cleaned.startswith("v"):
        cleaned = cleaned[1:]
    parts = re.findall(r"\d+", cleaned)
    return tuple(int(part) for part in parts)


def parse_github_repo(spec: str | None) -> str | None:
    if not spec:
        return None
    cleaned = spec.strip()
    if re.fullmatch(r"[\w.-]+/[\w.-]+", cleaned):
        return cleaned
    match = re.match(r"https?://github\.com/([\w.-]+)/([\w.-]+?)(?:\.git)?(?:/.*)?$", cleaned)
    if match:
        return f"{match.group(1)}/{match.group(2)}"
    return None


def github_repo_url(repo: str) -> str:
    return f"https://github.com/{repo}"


def _load_json(url: str, headers: dict[str, str] | None = None) -> Any:
    req = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode("utf-8"))


def github_latest_release_info(repo: str) -> dict[str, str]:
    headers = {"User-Agent": "style-extraction-suite-update-check"}

    latest_release_url = f"https://api.github.com/repos/{repo}/releases/latest"
    release_payload = _load_json(latest_release_url, headers=headers)
    if isinstance(release_payload, dict) and release_payload.get("tag_name"):
        tag = str(release_payload["tag_name"])
        zipball = release_payload.get("zipball_url") or f"https://api.github.com/repos/{repo}/zipball/{tag}"
        return {
            "version": tag,
            "ref": tag,
            "archive_url": str(zipball),
        }

    tags_url = f"https://api.github.com/repos/{repo}/tags"
    tags_payload = _load_json(tags_url, headers=headers)
    if isinstance(tags_payload, list) and tags_payload:
        first = tags_payload[0]
        name = first.get("name")
        zipball = first.get("zipball_url") or (f"https://api.github.com/repos/{repo}/zipball/{name}" if name else None)
        if name and zipball:
            return {
                "version": str(name),
                "ref": str(name),
                "archive_url": str(zipball),
            }

    raise SystemExit("Could not determine latest version from GitHub")


def github_release_info(repo: str, ref: str | None = None) -> dict[str, str]:
    if not ref:
        return github_latest_release_info(repo)
    cleaned_ref = ref.strip()
    return {
        "version": cleaned_ref,
        "ref": cleaned_ref,
        "archive_url": f"https://api.github.com/repos/{repo}/zipball/{cleaned_ref}",
    }


def find_repo_root(start: Path) -> Path:
    candidates = [start] + list(start.rglob("VERSION"))
    for candidate in candidates:
        root = candidate if candidate.is_dir() else candidate.parent
        if (root / "VERSION").exists() and (root / "scripts").is_dir():
            return root
    raise SystemExit(f"Could not locate extracted repository root under {start}")
