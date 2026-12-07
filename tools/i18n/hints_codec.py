#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "pyyaml>=6",
# ]
# ///
"""Safe Base64 codec for dsoxlab `challenge/hints.yaml` files.

Decodes `text_en` / `text_fr` / `text_ko` for translation review, and injects Base64-encoded
`text_ko` fields back into `challenge/hints.yaml` without disturbing existing formatting,
comments, `points`, `cost`, `text_en`, or `text_fr`.

Usage:
    uv run --script tools/i18n/hints_codec.py decode l1-first-terminal
    uv run --script tools/i18n/hints_codec.py decode l1-first-terminal --json
    uv run --script tools/i18n/hints_codec.py apply l1-first-terminal --json-file ko_hints.json
"""

from __future__ import annotations

import argparse
import base64
import binascii
import json
import re
import sys
from pathlib import Path

import yaml


def find_repo_root(start: Path) -> Path:
    cur = start.resolve()
    for parent in [cur, *cur.parents]:
        if (parent / "meta.yml").is_file():
            return parent
    return cur


def resolve_lab_dir(repo_root: Path, target: str) -> Path:
    candidate = Path(target)
    if candidate.is_dir() and (candidate / "lab.yaml").is_file():
        return candidate.resolve()
    for ly in sorted((repo_root / "labs").rglob("lab.yaml")):
        data = yaml.safe_load(ly.read_text(encoding="utf-8")) or {}
        if data.get("id") == target or ly.parent.name == target:
            return ly.parent
    raise SystemExit(f"Lab not found: {target}")


def decode_b64(val: str) -> str:
    try:
        return base64.b64decode(val, validate=True).decode("utf-8")
    except (binascii.Error, UnicodeDecodeError, ValueError):
        return val


def encode_b64(text: str) -> str:
    return base64.b64encode(text.encode("utf-8")).decode("ascii")


def cmd_decode(lab_dir: Path, as_json: bool) -> int:
    hf = lab_dir / "challenge" / "hints.yaml"
    if not hf.is_file():
        print(f"No hints.yaml in {lab_dir}", file=sys.stderr)
        return 1
    data = yaml.safe_load(hf.read_text(encoding="utf-8")) or {}
    rows = []
    for idx, h in enumerate(data.get("hints") or [], 1):
        rows.append(
            {
                "index": idx,
                "cost": h.get("cost", 10),
                "text_en": decode_b64(h.get("text_en", "")) if h.get("text_en") else "",
                "text_fr": decode_b64(h.get("text_fr", "")) if h.get("text_fr") else "",
                "text_ko": decode_b64(h.get("text_ko", "")) if h.get("text_ko") else "",
            }
        )
    if as_json:
        print(json.dumps({"lab": lab_dir.name, "points": data.get("points", 100), "hints": rows}, ensure_ascii=False, indent=2))
    else:
        print(f"=== {lab_dir.name} (points={data.get('points', 100)}, hints={len(rows)}) ===")
        for r in rows:
            print(f"\n--- Hint #{r['index']} (cost={r['cost']}) ---")
            print(f"EN: {r['text_en']}")
            print(f"FR: {r['text_fr']}")
            if r["text_ko"]:
                print(f"KO: {r['text_ko']}")
    return 0


def inject_text_ko(raw_yaml: str, ko_strings: list[str]) -> str:
    """Insert or update `text_ko: "<b64>"` immediately after each `text_fr:` line."""
    lines = raw_yaml.splitlines()
    # First remove any existing text_ko lines so re-applying is idempotent
    cleaned = [ln for ln in lines if not re.match(r"^\s+text_ko:\s*", ln)]

    out: list[str] = []
    hint_idx = 0
    for ln in cleaned:
        out.append(ln)
        m = re.match(r"^(\s+)text_fr:\s*", ln)
        if m:
            if hint_idx >= len(ko_strings):
                raise ValueError(
                    f"Too few Korean hints provided: got {len(ko_strings)}, need more."
                )
            indent = m.group(1)
            b64 = encode_b64(ko_strings[hint_idx].strip())
            out.append(f'{indent}text_ko: "{b64}"')
            hint_idx += 1

    if hint_idx != len(ko_strings):
        raise ValueError(
            f"Hint count mismatch: hints.yaml has {hint_idx} text_fr entries, "
            f"got {len(ko_strings)} Korean strings."
        )
    return "\n".join(out) + "\n"


def cmd_apply(lab_dir: Path, json_file: Path) -> int:
    hf = lab_dir / "challenge" / "hints.yaml"
    if not hf.is_file():
        raise SystemExit(f"No hints.yaml in {lab_dir}")
    payload = json.loads(json_file.read_text(encoding="utf-8"))
    if isinstance(payload, list):
        ko_list = [str(x) for x in payload]
    elif isinstance(payload, dict) and "hints" in payload:
        ko_list = [str(x["text_ko"] if isinstance(x, dict) else x) for x in payload["hints"]]
    else:
        raise SystemExit("JSON must be a list of strings or {'hints': [...]}")

    raw = hf.read_text(encoding="utf-8")
    updated = inject_text_ko(raw, ko_list)
    # Round-trip verification before writing
    parsed = yaml.safe_load(updated)
    for idx, (h, expected) in enumerate(zip(parsed["hints"], ko_list), 1):
        decoded = decode_b64(h["text_ko"])
        if decoded != expected.strip():
            raise SystemExit(f"Round-trip mismatch on hint #{idx}")
    hf.write_text(updated, encoding="utf-8")
    print(f"Updated {hf} ({len(ko_list)} text_ko hints encoded & verified).")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Base64 hints.yaml codec for dsoxlab.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_dec = sub.add_parser("decode", help="Decode hints.yaml for a lab.")
    p_dec.add_argument("lab", help="Lab ID or directory path.")
    p_dec.add_argument("--json", action="store_true", help="Output JSON.")

    p_app = sub.add_parser("apply", help="Encode and inject text_ko into hints.yaml.")
    p_app.add_argument("lab", help="Lab ID or directory path.")
    p_app.add_argument("--json-file", type=Path, required=True, help="JSON file with Korean hint texts.")

    args = parser.parse_args()
    repo_root = find_repo_root(Path.cwd())
    lab_dir = resolve_lab_dir(repo_root, args.lab)

    if args.cmd == "decode":
        return cmd_decode(lab_dir, args.json)
    if args.cmd == "apply":
        return cmd_apply(lab_dir, args.json_file)
    return 1


if __name__ == "__main__":
    sys.exit(main())
