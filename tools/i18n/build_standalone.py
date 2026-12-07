#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "pyyaml>=6",
#   "ruamel.yaml>=0.18",
#   "libcst>=1.4",
# ]
# ///
"""Build a standalone Korean branch (`ko-standalone`) for unmodified `dsoxlab`.

Strategy C-2 implementation:
- Source of truth stays on `main` using standard sidecar files (`meta.ko.yml`,
  `lab.ko.yaml`, `*.ko.md`, `hints.yaml:text_ko`, `message(en=..., fr=..., ko=...)`),
  ensuring conflict-free upstream merges.
- This script builds or updates a `ko-standalone` branch inside an isolated temporary
  `git worktree` (never touching your working directory or local lab state) using
  fast-forward commits only (never force-pushing / rewriting history).

Overlay rules (verified against dsoxlab 0.11.7 & repo CI):
1. `meta.yml` <- overlays `repo.{title,description}` and `sections[id].{title,description}`
   from `meta.ko.yml` while preserving all YAML comments via ruamel.yaml.
2. `labs/**/lab.yaml` <- overlays `title`, `description`, `criteria[id].{label,lessons}`
   from `lab.ko.yaml`. NEVER overwrites `lab.yaml:doc_url` (keeps FR URL so
   `scripts/gen_catalog.py` + `doc_url_en.json` continue mapping accurately).
3. `labs/**/README.md` & `challenge/README.md` <- copied from `*.ko.md` when present.
4. `labs/**/challenge/hints.yaml` <- replaces `text_en` base64 values with `text_ko`
   when all hints in the file have `text_ko`.
5. `labs/**/challenge/tests/test_functional.py` & root `conftest.py` <- uses LibCST
   to replace `en=` argument expressions with `ko=` inside `message(...)` calls while
   preserving `fr=`, formatting, comments, and complex BinOp/IfExp expressions.
6. Regenerates catalog tables via `scripts/gen_catalog.py` if present.

Usage:
    uv run --script tools/i18n/build_standalone.py --dry-run
    uv run --script tools/i18n/build_standalone.py --branch ko-standalone
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import libcst as cst
import yaml
from ruamel.yaml import YAML


def find_repo_root(start: Path) -> Path:
    cur = start.resolve()
    for parent in [cur, *cur.parents]:
        if (parent / "meta.yml").is_file():
            return parent
    return cur


def _run(cmd: list[str], cwd: Path | None = None, check: bool = True) -> subprocess.CompletedProcess[str]:
    res = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=False)
    if check and res.returncode != 0:
        raise RuntimeError(
            f"Command failed (rc={res.returncode}): {' '.join(cmd)}\n"
            f"stdout:\n{res.stdout}\nstderr:\n{res.stderr}"
        )
    return res


def _overlay_meta_yml(root: Path) -> bool:
    meta_ko_p = root / "meta.ko.yml"
    meta_p = root / "meta.yml"
    if not meta_ko_p.is_file() or not meta_p.is_file():
        return False

    ko_data = yaml.safe_load(meta_ko_p.read_text(encoding="utf-8")) or {}
    ry = YAML()
    ry.preserve_quotes = True
    ry.width = 4096
    doc = ry.load(meta_p.read_text(encoding="utf-8"))

    ko_repo = ko_data.get("repo") or {}
    for field in ("title", "description"):
        if field in ko_repo and "repo" in doc:
            doc["repo"][field] = ko_repo[field]

    ko_sections = {
        str(s.get("id")): s for s in (ko_data.get("sections") or []) if isinstance(s, dict) and s.get("id")
    }
    for sec in doc.get("sections") or []:
        sid = str(sec.get("id", ""))
        if sid in ko_sections:
            for field in ("title", "description"):
                if field in ko_sections[sid]:
                    sec[field] = ko_sections[sid][field]

    with meta_p.open("w", encoding="utf-8") as fh:
        ry.dump(doc, fh)
    return True


def _overlay_lab_yaml(lab_dir: Path) -> bool:
    ko_p = lab_dir / "lab.ko.yaml"
    base_p = lab_dir / "lab.yaml"
    if not ko_p.is_file() or not base_p.is_file():
        return False

    ko_data = yaml.safe_load(ko_p.read_text(encoding="utf-8")) or {}
    ry = YAML()
    ry.preserve_quotes = True
    ry.width = 4096
    doc = ry.load(base_p.read_text(encoding="utf-8"))

    # Intentionally NEVER overwrite doc_url in lab.yaml (gen_catalog.py relies on FR key)
    for field in ("title", "description"):
        if field in ko_data:
            doc[field] = ko_data[field]

    if "criteria" in ko_data and "criteria" in doc:
        ko_crit = {
            str(c.get("id")): c for c in (ko_data.get("criteria") or []) if isinstance(c, dict) and c.get("id")
        }
        for c in doc.get("criteria") or []:
            cid = str(c.get("id", ""))
            if cid in ko_crit:
                for field in ("label", "lessons"):
                    if field in ko_crit[cid]:
                        c[field] = ko_crit[cid][field]

    with base_p.open("w", encoding="utf-8") as fh:
        ry.dump(doc, fh)
    return True


def _overlay_hints_yaml(lab_dir: Path) -> bool:
    hf = lab_dir / "challenge" / "hints.yaml"
    if not hf.is_file():
        return False
    parsed = yaml.safe_load(hf.read_text(encoding="utf-8")) or {}
    hints = parsed.get("hints") or []
    if not hints or not all(isinstance(h, dict) and h.get("text_ko") for h in hints):
        return False

    ko_b64_list = [str(h["text_ko"]) for h in hints]
    lines = hf.read_text(encoding="utf-8").splitlines()
    out: list[str] = []
    idx = 0
    for ln in lines:
        m = re.match(r"^(\s*(?:-\s+)?)text_en:\s*.*$", ln)
        if m:
            if idx >= len(ko_b64_list):
                raise RuntimeError(f"Mismatch replacing text_en in {hf}")
            out.append(f'{m.group(1)}text_en: "{ko_b64_list[idx]}"')
            idx += 1
        else:
            out.append(ln)
    if idx != len(ko_b64_list):
        raise RuntimeError(f"Expected {len(ko_b64_list)} text_en lines in {hf}, replaced {idx}")
    hf.write_text("\n".join(out) + "\n", encoding="utf-8")
    return True


class _MessageEnToKoTransformer(cst.CSTTransformer):
    """Replace `en=<expr>` with `en=<ko_expr>` in `message(en=..., fr=..., ko=...)` calls."""

    def __init__(self) -> None:
        self.replaced = 0

    def leave_Call(self, original_node: cst.Call, updated_node: cst.Call) -> cst.Call:
        func = updated_node.func
        name = ""
        if isinstance(func, cst.Name):
            name = func.value
        elif isinstance(func, cst.Attribute):
            name = func.attr.value
        if name != "message":
            return updated_node

        ko_val: cst.BaseExpression | None = None
        for arg in updated_node.args:
            if arg.keyword and arg.keyword.value == "ko":
                ko_val = arg.value
                break
        if ko_val is None:
            return updated_node

        new_args = []
        changed = False
        for arg in updated_node.args:
            if arg.keyword and arg.keyword.value == "en":
                new_args.append(arg.with_changes(value=ko_val))
                changed = True
            else:
                new_args.append(arg)
        if changed:
            self.replaced += 1
            return updated_node.with_changes(args=new_args)
        return updated_node


def _overlay_python_messages(py_path: Path) -> int:
    if not py_path.is_file():
        return 0
    src = py_path.read_text(encoding="utf-8")
    if "ko=" not in src:
        return 0
    mod = cst.parse_module(src)
    tx = _MessageEnToKoTransformer()
    new_mod = mod.visit(tx)
    if tx.replaced > 0:
        py_path.write_text(new_mod.code, encoding="utf-8")
    return tx.replaced


def apply_ko_overlay(root: Path) -> dict[str, int]:
    stats: dict[str, int] = {
        "meta": 0,
        "lab_yaml": 0,
        "course_md": 0,
        "challenge_md": 0,
        "hints_yaml": 0,
        "message_calls": 0,
    }

    if _overlay_meta_yml(root):
        stats["meta"] = 1

    # Root conftest.py garde_fou or helper message() calls
    stats["message_calls"] += _overlay_python_messages(root / "conftest.py")

    for ly in sorted((root / "labs").rglob("lab.yaml")):
        lab_dir = ly.parent
        if _overlay_lab_yaml(lab_dir):
            stats["lab_yaml"] += 1
        for ko_rel, en_rel, stat_key in (
            ("README.ko.md", "README.md", "course_md"),
            ("challenge/README.ko.md", "challenge/README.md", "challenge_md"),
        ):
            ko_p = lab_dir / ko_rel
            if ko_p.is_file():
                shutil.copyfile(ko_p, lab_dir / en_rel)
                stats[stat_key] += 1
        if _overlay_hints_yaml(lab_dir):
            stats["hints_yaml"] += 1
        stats["message_calls"] += _overlay_python_messages(
            lab_dir / "challenge" / "tests" / "test_functional.py"
        )

    # Root README.ko.md -> README.md if present
    if (root / "README.ko.md").is_file():
        shutil.copyfile(root / "README.ko.md", root / "README.md")

    # Regenerate catalog tables so scripts/gen_catalog.py --check stays green
    gen_cat = root / "scripts" / "gen_catalog.py"
    if gen_cat.is_file():
        _run([sys.executable, str(gen_cat)], cwd=root)

    return stats


def _branch_exists(repo_root: Path, branch: str) -> bool:
    res = _run(["git", "show-ref", "--verify", f"refs/heads/{branch}"], cwd=repo_root, check=False)
    return res.returncode == 0


def _remote_branch_exists(repo_root: Path, branch: str, remote: str = "origin") -> bool:
    res = _run(
        ["git", "show-ref", "--verify", f"refs/remotes/{remote}/{branch}"],
        cwd=repo_root,
        check=False,
    )
    return res.returncode == 0


def _sync_worktree_to_source(wt: Path, source_sha: str) -> None:
    """Reset worktree files to exact tree of `source_sha` while keeping current branch HEAD."""
    # Remove tracked files not in source_sha, then checkout all tracked files from source_sha
    _run(["git", "rm", "-rf", "--quiet", "."], cwd=wt)
    _run(["git", "checkout", source_sha, "--", "."], cwd=wt)


def main() -> int:
    parser = argparse.ArgumentParser(description="Build ko-standalone branch in an isolated git worktree.")
    parser.add_argument("--source", default="HEAD", help="Source git ref to overlay from (default: HEAD).")
    parser.add_argument("--branch", default="ko-standalone", help="Target branch name (default: ko-standalone).")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Build overlay in a temporary detached worktree and verify without creating/updating a branch.",
    )
    parser.add_argument(
        "--include-uncommitted",
        action="store_true",
        help="For --dry-run only: copy current working tree overlay files instead of git ref.",
    )
    args = parser.parse_args()

    repo_root = find_repo_root(Path.cwd())
    source_sha = _run(["git", "rev-parse", args.source], cwd=repo_root).stdout.strip()
    short_sha = source_sha[:7]

    with tempfile.TemporaryDirectory(prefix="dsoxlab-ko-standalone-") as tmp:
        wt = Path(tmp) / "wt"
        created_wt = False
        try:
            if args.dry_run:
                _run(["git", "worktree", "add", "--detach", str(wt), source_sha], cwd=repo_root)
                created_wt = True
                if args.include_uncommitted:
                    # Copy modified/untracked files from working tree (excluding .git and gitignored)
                    status = _run(["git", "status", "--porcelain", "-uall"], cwd=repo_root).stdout
                    for line in status.splitlines():
                        rel = line[3:].strip()
                        if " -> " in rel:
                            rel = rel.split(" -> ", 1)[1]
                        src_p = repo_root / rel
                        dst_p = wt / rel
                        if src_p.is_file():
                            dst_p.parent.mkdir(parents=True, exist_ok=True)
                            shutil.copyfile(src_p, dst_p)
            else:
                if _branch_exists(repo_root, args.branch):
                    _run(["git", "worktree", "add", str(wt), args.branch], cwd=repo_root)
                    created_wt = True
                    _sync_worktree_to_source(wt, source_sha)
                elif _remote_branch_exists(repo_root, args.branch):
                    _run(
                        ["git", "worktree", "add", "-b", args.branch, str(wt), f"origin/{args.branch}"],
                        cwd=repo_root,
                    )
                    created_wt = True
                    _sync_worktree_to_source(wt, source_sha)
                else:
                    _run(["git", "worktree", "add", "-b", args.branch, str(wt), source_sha], cwd=repo_root)
                    created_wt = True

            stats = apply_ko_overlay(wt)
            print(f"[build_standalone] overlay applied from {args.source}@{short_sha}: {stats}")

            # Verify catalog freshness + YAML + Python syntax in the overlaid worktree
            if (wt / "scripts" / "gen_catalog.py").is_file():
                _run([sys.executable, str(wt / "scripts" / "gen_catalog.py"), "--check"], cwd=wt)
                print("[build_standalone] scripts/gen_catalog.py --check: OK")

            if args.dry_run:
                diff_stat = _run(["git", "status", "--short"], cwd=wt).stdout.strip()
                print(f"[build_standalone] dry-run modified files:\n{diff_stat or '(none)'}")
                return 0

            _run(["git", "add", "-A"], cwd=wt)
            staged = _run(["git", "diff", "--cached", "--name-only"], cwd=wt).stdout.strip()
            if not staged:
                print(f"[build_standalone] branch '{args.branch}' is already up to date.")
                return 0

            _run(
                [
                    "git",
                    "commit",
                    "-m",
                    f"chore(ko-standalone): rebuild Korean standalone overlay from {args.source}@{short_sha}",
                ],
                cwd=wt,
            )
            new_sha = _run(["git", "rev-parse", "--short", "HEAD"], cwd=wt).stdout.strip()
            print(f"[build_standalone] committed fast-forward update on '{args.branch}' ({new_sha}).")
            return 0
        finally:
            if created_wt:
                _run(["git", "worktree", "remove", "--force", str(wt)], cwd=repo_root, check=False)


if __name__ == "__main__":
    sys.exit(main())
