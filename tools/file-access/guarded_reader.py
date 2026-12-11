#!/usr/bin/env python3
"""Minimal reference implementation of identity-aware, allow-list file reads.

The caller MUST supply actor_id from a trusted, authenticated channel adapter.
Never let an LLM or end user choose actor_id.
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import sys
from pathlib import Path
from typing import Any


class AccessDenied(Exception):
    """Raised when an identity or requested path is not authorized."""


def load_policy(policy_path: Path) -> dict[str, Any]:
    with policy_path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def resolve_workspace(policy_path: Path, configured_root: str) -> Path:
    # The example policy is stored in permissions/, so ".." resolves to repo root.
    root = (policy_path.parent / configured_root).resolve()
    if not root.is_dir():
        raise ValueError(f"Workspace root does not exist: {root}")
    return root


def is_allowed(relative_path: str, patterns: list[str]) -> bool:
    normalized = relative_path.replace("\\", "/").lstrip("/")
    return any(fnmatch.fnmatchcase(normalized, pattern) for pattern in patterns)


def read_authorized_file(
    *,
    actor_id: str,
    relative_path: str,
    policy: dict[str, Any],
    workspace_root: Path,
) -> str:
    """Authorize and read a file. actor_id must come from a trusted adapter."""
    mapping = policy.get("identity_mapping", {})
    role = mapping.get(actor_id)

    if role is None:
        raise AccessDenied("Unknown identity; access denied.")

    role_policy = policy.get("roles", {}).get(role)
    if not role_policy:
        raise AccessDenied("No role policy found; access denied.")

    candidate = (workspace_root / relative_path).resolve()

    # Ensure the resolved path remains inside the configured workspace.
    try:
        candidate.relative_to(workspace_root.resolve())
    except ValueError as exc:
        raise AccessDenied("Path is outside the workspace; access denied.") from exc

    if not candidate.is_file():
        raise FileNotFoundError("Requested file does not exist.")

    normalized = candidate.relative_to(workspace_root.resolve()).as_posix()

    # Explicit deny rules take precedence over allow rules.
    if is_allowed(normalized, role_policy.get("deny", [])):
        raise AccessDenied("This identity is not allowed to read the requested file.")

    if not is_allowed(normalized, role_policy.get("allow", [])):
        raise AccessDenied("This identity is not allowed to read the requested file.")

    return candidate.read_text(encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--policy", required=True, type=Path)
    parser.add_argument("--actor", required=True, help="Trusted identity ID (local demo only)")
    parser.add_argument("--path", required=True, help="Workspace-relative file path")
    args = parser.parse_args()

    try:
        policy = load_policy(args.policy.resolve())
        workspace = resolve_workspace(args.policy.resolve(), policy.get("workspace_root", ".."))
        content = read_authorized_file(
            actor_id=args.actor,
            relative_path=args.path,
            policy=policy,
            workspace_root=workspace,
        )
    except AccessDenied as exc:
        print(f"ACCESS DENIED: {exc}", file=sys.stderr)
        return 2
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print(content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
