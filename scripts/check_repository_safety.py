#!/usr/bin/env python3
"""Reject private paths and obvious secret material from Git-tracked files."""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

PRIVATE_RUNTIME_NAMES = {
    "auth.json",
    "history.jsonl",
    "session_index.jsonl",
}
SECRET_PATTERNS = (
    re.compile(r"-----BEGIN (?:[A-Z ]+ )?PRIVATE KEY-----"),
    re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b"),
    re.compile(r"\bgh[opusr]_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bAKIA[A-Z0-9]{16}\b"),
)
MAX_TEXT_SCAN_BYTES = 2 * 1024 * 1024


@dataclass(frozen=True)
class RepositorySafetyIssue:
    path: str
    reason: str


def _private_path_reason(relative_path: PurePosixPath) -> str | None:
    path_text = relative_path.as_posix()
    is_private_env = relative_path.name.startswith(".env.") and path_text != ".env.example"
    if path_text == ".env" or is_private_env:
        return "local environment files must not be tracked"
    if path_text == "docs/clinical" or path_text.startswith("docs/clinical/"):
        return "private clinical onboarding material must remain untracked"
    if relative_path.name == ".DS_Store":
        return "macOS metadata must not be tracked"
    if ".codex" in relative_path.parts and (
        relative_path.name in PRIVATE_RUNTIME_NAMES
        or relative_path.name.startswith(("logs_", "state_"))
        or "browser" in relative_path.parts
        or "cache" in relative_path.parts
        or "shell_snapshots" in relative_path.parts
        or ".tmp" in relative_path.parts
    ):
        return "Codex secret or runtime state must not be tracked"
    return None


def scan_tracked_files(root: Path, tracked_paths: Iterable[str]) -> list[RepositorySafetyIssue]:
    """Scan an explicit Git path list so ignored local files remain out of scope."""

    root = root.resolve()
    issues: list[RepositorySafetyIssue] = []
    for raw_path in tracked_paths:
        relative_path = PurePosixPath(raw_path)
        if relative_path.is_absolute() or ".." in relative_path.parts:
            issues.append(
                RepositorySafetyIssue(raw_path, "tracked path resolves outside repository")
            )
            continue

        private_reason = _private_path_reason(relative_path)
        if private_reason:
            issues.append(RepositorySafetyIssue(raw_path, private_reason))
            continue

        path = root.joinpath(*relative_path.parts)
        if not path.is_file() or path.is_symlink():
            continue
        try:
            content = path.read_bytes()
        except OSError as error:
            issues.append(
                RepositorySafetyIssue(raw_path, f"tracked file could not be read: {error}")
            )
            continue
        if len(content) > MAX_TEXT_SCAN_BYTES or b"\x00" in content:
            continue
        text = content.decode("utf-8", errors="ignore")
        if any(pattern.search(text) for pattern in SECRET_PATTERNS):
            issues.append(RepositorySafetyIssue(raw_path, "secret-like content detected"))

    return issues


def git_tracked_paths(root: Path) -> list[str]:
    result = subprocess.run(
        ["git", "ls-files", "-z"],
        cwd=root,
        check=True,
        capture_output=True,
    )
    return [item.decode("utf-8") for item in result.stdout.split(b"\x00") if item]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    arguments = parser.parse_args(argv)
    root = arguments.root.resolve()

    try:
        paths = git_tracked_paths(root)
    except (OSError, subprocess.CalledProcessError) as error:
        print(f"Repository safety: fail ({error})", file=sys.stderr)
        return 1

    issues = scan_tracked_files(root, paths)
    if issues:
        print("Repository safety: fail")
        for issue in issues:
            print(f"ERROR {issue.path}: {issue.reason}")
        return 1

    print(f"Repository safety: pass ({len(paths)} tracked files scanned)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
