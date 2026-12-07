#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "pyyaml>=6",
# ]
# ///
"""Upstream-sync translation manifest tracker for dsoxlab Korean localization.

Records SHA-256 digests of English and French source files alongside each translated Korean
artifact so that after `git merge upstream/main`, only files whose source actually changed
are flagged as stale.

Usage:
    uv run --script tools/i18n/manifest.py update
    uv run --script tools/i18n/manifest.py status
"""

from __future__ import annotations

import argparse
import ast
import datetime
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import yaml


def find_repo_root(start: Path) -> Path:
    cur = start.resolve()
    for parent in [cur, *cur.parents]:
        if (parent / "meta.yml").is_file():
            return parent
    return cur


def sha256_file(path: Path) -> str | None:
    if not path.is_file():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git_rev(repo_root: Path, ref: str) -> str:
    res = subprocess.run(
        ["git", "-C", str(repo_root), "rev-parse", ref],
        capture_output=True,
        text=True,
        check=False,
    )
    return res.stdout.strip() if res.returncode == 0 else "unknown"


def _hints_ko_state(hf: Path) -> tuple[bool, bool]:
    """Return (has_any_ko, has_all_ko) for a challenge/hints.yaml file."""
    if not hf.is_file():
        return False, False
    data = yaml.safe_load(hf.read_text(encoding="utf-8")) or {}
    hints = data.get("hints") or []
    if not hints:
        return False, False
    flags = [isinstance(h, dict) and bool(h.get("text_ko")) for h in hints]
    return any(flags), all(flags)


def _hints_source_sha(hf: Path) -> str | None:
    """Hash parsed hints.yaml structure excluding `text_ko` keys (multiline & order safe)."""
    if not hf.is_file():
        return None
    data = yaml.safe_load(hf.read_text(encoding="utf-8")) or {}
    hints = [
        {k: v for k, v in h.items() if k != "text_ko"}
        for h in (data.get("hints") or [])
        if isinstance(h, dict)
    ]
    payload = json.dumps({"hints": hints}, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _test_ko_state(tf: Path) -> tuple[bool, bool]:
    """Return (has_any_ko, has_all_ko) for message() calls in a test_functional.py file."""
    if not tf.is_file():
        return False, False
    tree = ast.parse(tf.read_text(encoding="utf-8"))
    calls = [
        n for n in ast.walk(tree)
        if isinstance(n, ast.Call)
        and (n.func.attr if isinstance(n.func, ast.Attribute) else getattr(n.func, "id", "")) == "message"
    ]
    if not calls:
        return False, False
    flags = [any(kw.arg == "ko" for kw in c.keywords) for c in calls]
    return any(flags), all(flags)


def _test_en_fr_sha(tf: Path) -> str | None:
    """Hash only en= and fr= arguments of message() calls so editing ko= doesn't mark stale."""
    if not tf.is_file():
        return None
    tree = ast.parse(tf.read_text(encoding="utf-8"))
    parts: list[str] = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Call):
            fn = n.func.attr if isinstance(n.func, ast.Attribute) else getattr(n.func, "id", "")
            if fn == "message":
                for kw in n.keywords:
                    if kw.arg in ("en", "fr"):
                        parts.append(f"{kw.arg}={ast.unparse(kw.value)}")
    return hashlib.sha256("\n".join(parts).encode("utf-8")).hexdigest()


def scan_entries(repo_root: Path) -> dict[str, dict[str, Any]]:
    entries: dict[str, dict[str, Any]] = {}
    if (repo_root / "meta.ko.yml").is_file():
        entries["meta.ko.yml"] = {
            "kind": "meta",
            "source_en": "meta.yml",
            "en_sha256": sha256_file(repo_root / "meta.yml"),
            "source_fr": "meta.fr.yml",
            "fr_sha256": sha256_file(repo_root / "meta.fr.yml"),
        }

    if (repo_root / "README.ko.md").is_file():
        entries["README.ko.md"] = {
            "kind": "root_readme",
            "source_en": "README.md",
            "en_sha256": sha256_file(repo_root / "README.md"),
            "source_fr": "README.fr.md",
            "fr_sha256": sha256_file(repo_root / "README.fr.md"),
        }

    for ly in sorted((repo_root / "labs").rglob("lab.yaml")):
        lab_dir = ly.parent
        rel_dir = lab_dir.relative_to(repo_root).as_posix()

        for ko_name, en_name, fr_name, kind in (
            ("lab.ko.yaml", "lab.yaml", "lab.fr.yaml", "lab_meta"),
            ("challenge/README.ko.md", "challenge/README.md", "challenge/README.fr.md", "challenge"),
            ("README.ko.md", "README.md", "README.fr.md", "course"),
        ):
            if (lab_dir / ko_name).is_file():
                entries[f"{rel_dir}/{ko_name}"] = {
                    "kind": kind,
                    "source_en": f"{rel_dir}/{en_name}",
                    "en_sha256": sha256_file(lab_dir / en_name),
                    "source_fr": f"{rel_dir}/{fr_name}",
                    "fr_sha256": sha256_file(lab_dir / fr_name),
                }

        hf = lab_dir / "challenge" / "hints.yaml"
        has_any_h, has_all_h = _hints_ko_state(hf)
        if has_any_h:
            entry_h: dict[str, Any] = {
                "kind": "hints",
                "source_en": f"{rel_dir}/challenge/hints.yaml",
                "en_sha256": _hints_source_sha(hf),
            }
            if not has_all_h:
                entry_h["partial"] = True
            entries[f"{rel_dir}/challenge/hints.yaml#text_ko"] = entry_h

        tf = lab_dir / "challenge" / "tests" / "test_functional.py"
        has_any_t, has_all_t = _test_ko_state(tf)
        if has_any_t:
            entry_t: dict[str, Any] = {
                "kind": "test_messages",
                "source_en": f"{rel_dir}/challenge/tests/test_functional.py",
                "en_sha256": _test_en_fr_sha(tf),
            }
            if not has_all_t:
                entry_t["partial"] = True
            entries[f"{rel_dir}/challenge/tests/test_functional.py#ko"] = entry_t

    return entries


def cmd_update(repo_root: Path) -> int:
    manifest_path = repo_root / "tools" / "i18n" / "translation-manifest.json"
    glossary = yaml.safe_load((repo_root / "tools" / "i18n" / "glossary.ko.yaml").read_text(encoding="utf-8"))
    entries = scan_entries(repo_root)
    doc = {
        "schema_version": 1,
        "glossary_version": glossary.get("version", "1.0.0"),
        "upstream_commit": git_rev(repo_root, "upstream/main"),
        "updated_at": datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "files": entries,
    }
    manifest_path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {manifest_path.relative_to(repo_root)} ({len(entries)} translated artifacts tracked).")
    return 0


def cmd_status(repo_root: Path) -> int:
    manifest_path = repo_root / "tools" / "i18n" / "translation-manifest.json"
    total_labs = len(list((repo_root / "labs").rglob("lab.yaml")))
    total_hints = len(list((repo_root / "labs").rglob("hints.yaml")))
    current = scan_entries(repo_root)

    counts: dict[str, int] = {}
    for v in current.values():
        counts[v["kind"]] = counts.get(v["kind"], 0) + 1

    print(f"Catalog labs: {total_labs} (with hints.yaml: {total_hints})")
    print(f"  meta.ko.yml   : {counts.get('meta', 0)}/1")
    print(f"  README.ko.md  : {counts.get('root_readme', 0)}/1")
    print(f"  lab.ko.yaml   : {counts.get('lab_meta', 0)}/{total_labs}")
    print(f"  challenge ko  : {counts.get('challenge', 0)}/{total_labs}")
    print(f"  hints text_ko : {counts.get('hints', 0)}/{total_hints}")
    print(f"  test msg ko=  : {counts.get('test_messages', 0)}/{total_labs}")
    print(f"  course ko     : {counts.get('course', 0)}/{total_labs}")

    if not manifest_path.is_file():
        print("\nNo translation-manifest.json yet. Run `manifest.py update`.")
        return 0

    recorded = (json.loads(manifest_path.read_text(encoding="utf-8")) or {}).get("files") or {}
    stale: list[str] = []
    for key, rec in recorded.items():
        cur = current.get(key)
        if cur is None:
            stale.append(f"{key} (REMOVED)")
            continue
        if cur.get("partial"):
            stale.append(f"{key} (PARTIAL / SOURCE CHANGED)")
            continue
        if cur.get("en_sha256") != rec.get("en_sha256") or cur.get("fr_sha256") != rec.get("fr_sha256"):
            stale.append(f"{key} (SOURCE CHANGED)")

    if stale:
        print(f"\nStale translations ({len(stale)}):")
        for s in stale:
            print(f"  - {s}")
        return 1
    print("\nAll tracked translations are up to date with recorded source hashes.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Translation manifest manager.")
    parser.add_argument("cmd", choices=["update", "status"])
    args = parser.parse_args()
    repo_root = find_repo_root(Path.cwd())
    return cmd_update(repo_root) if args.cmd == "update" else cmd_status(repo_root)


if __name__ == "__main__":
    sys.exit(main())
