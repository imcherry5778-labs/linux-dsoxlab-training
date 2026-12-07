#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "pyyaml>=6",
#   "markdown-it-py==4.3.0",
# ]
# ///
"""Zero-defect Korean localization QA linter for dsoxlab catalogs.

Reusable across any dsoxlab catalog (discovers labs recursively via `labs/**/lab.yaml`).
Uses `markdown-it-py==4.3.0` — the exact parser embedded in `dsoxlab`'s Rich renderer —
so CommonMark Korean emphasis glitches (`**` surviving in rendered text) are caught
with 100% fidelity before reaching the terminal.

Usage:
    uv run --script tools/i18n/lint_ko.py
    uv run --script tools/i18n/lint_ko.py --labs l1-first-terminal l2-lvm-extend-persist
    uv run --script tools/i18n/lint_ko.py --strict-completeness
"""

from __future__ import annotations

import argparse
import ast
import base64
import binascii
import json
import re
import sys
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml
from markdown_it import MarkdownIt

KNOWN_META_LANG_KEYS = frozenset({"repo", "sections"})
KNOWN_META_REPO_KEYS = frozenset({"title", "description"})
KNOWN_META_SECTION_KEYS = frozenset({"id", "title", "description"})
KNOWN_LAB_LANG_KEYS = frozenset({"id", "title", "description", "doc_url", "criteria"})
KNOWN_CRITERIA_LANG_KEYS = frozenset({"id", "label", "lessons"})

HANGUL_RE = re.compile(r"[\uac00-\ud7a3]")
URL_RE = re.compile(r"https?://[^\s<>)\"']+")
UNIT_RE = re.compile(r"(?<![A-Za-z])(KiB|MiB|GiB|TiB)(?![A-Za-z])")
# Detect Korean particle directly attached after dynamic f-string placeholder:
# e.g. f"'{value}'는 ..." or f"{name}을 ..."
DYNAMIC_PARTICLE_RE = re.compile(
    r"\}(?:['\"`])?(?:은|는|이|가|을|를|과|와|으로|로|이랑|랑)(?:\s|[.,!?:;'\"`]|$)"
)
# CommonMark broken single-asterisk italic emphasis in rendered text tokens
ORPHAN_ITALIC_RE = re.compile(r"(?<!\*)\*[^*\s][^*]*\*(?!\*)")
# Detect technical inline code tokens that must survive verbatim into Korean translation
TECH_CODE_RE = re.compile(
    r"^(?:/[A-Za-z0-9._/+~*:-]+|--[a-z0-9-]+|[A-Za-z0-9._-]+\.lab|<value>|"
    r"[A-Z][A-Z0-9_]{2,}|[0-7]{4}|\d+/(?:tcp|udp)|[a-z0-9_-]+\.(?:txt|csv|log|sh|yaml|yml|conf|service|timer|crt|pem|gz|bz2|repo))$"
)
BOX_DRAW_RE = re.compile(r"[┌┐└┘│─├└→]")
FLOW_CONNECTOR_RE = re.compile(r"^\s*(?:\||v|↓|▼)\s*$")


@dataclass
class Issue:
    severity: str  # "ERROR" | "WARN"
    path: str
    code: str
    detail: str

    def format(self) -> str:
        return f"[{self.severity}] {self.path} ({self.code}): {self.detail}"


def find_repo_root(start: Path) -> Path:
    cur = start.resolve()
    for parent in [cur, *cur.parents]:
        if (parent / "meta.yml").is_file():
            return parent
    return cur


def load_doc_url_en(repo_root: Path) -> dict[str, str]:
    path = repo_root / "scripts" / "doc_url_en.json"
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8")) or {}


def _pipe_display_columns(line: str) -> list[int]:
    """Return terminal display-column offsets of `│` accounting for wide CJK chars."""
    cols: list[int] = []
    col = 0
    for ch in line:
        if ch == "│":
            cols.append(col)
        col += 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1
    return cols


def load_glossary(repo_root: Path) -> dict[str, Any]:
    path = repo_root / "tools" / "i18n" / "glossary.ko.yaml"
    if not path.is_file():
        return {"terms": [], "style": {"max_title_chars": 42}}
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def collect_avoid_terms(glossary: dict[str, Any]) -> list[tuple[str, str]]:
    pairs: list[tuple[str, str]] = []
    for entry in glossary.get("terms") or []:
        preferred = str(entry.get("ko", ""))
        for bad in entry.get("avoid") or []:
            if bad:
                pairs.append((str(bad), preferred))
    return pairs


AVOID_EXEMPTIONS: dict[str, tuple[str, ...]] = {
    "프로파일": ("프로파일링",),
}


def check_avoid_terms(
    text: str, avoid_pairs: list[tuple[str, str]], rel_path: str, issues: list[Issue]
) -> None:
    for bad, preferred in avoid_pairs:
        haystack = text
        for exempt in AVOID_EXEMPTIONS.get(bad, ()):
            haystack = haystack.replace(exempt, "")
        if bad in haystack:
            issues.append(
                Issue(
                    "ERROR",
                    rel_path,
                    "glossary_avoid",
                    f"금지 변형어 '{bad}' 발견 -> 표준어 '{preferred}' 사용 필요",
                )
            )


def _walk_inline_tokens(tokens: list[Any]):
    for tok in tokens:
        yield tok
        if tok.children:
            yield from _walk_inline_tokens(tok.children)


def _extract_md_structure(md: MarkdownIt, text: str) -> dict[str, Any]:
    tokens = md.parse(text)
    headings: list[int] = []
    fences: list[tuple[str, str]] = []
    tables: list[tuple[int, int]] = []
    links: set[str] = set()
    code_inlines: set[str] = set()
    prose_chunks: list[str] = []
    orphan_emphasis: list[tuple[int, str]] = []

    in_table = False
    in_thead = False
    col_count = 0
    row_count = 0

    for tok in tokens:
        if tok.type == "heading_open":
            headings.append(int(tok.tag[1]))
        elif tok.type == "fence":
            lang = (tok.info or "").strip().split()[0] if (tok.info or "").strip() else ""
            fences.append((lang, tok.content))
        elif tok.type == "table_open":
            in_table = True
            col_count = 0
            row_count = 0
        elif tok.type == "thead_open" and in_table:
            in_thead = True
        elif tok.type == "th_open" and in_thead:
            col_count += 1
        elif tok.type == "thead_close":
            in_thead = False
        elif tok.type == "tr_open" and in_table:
            row_count += 1
        elif tok.type == "table_close":
            tables.append((col_count, row_count))
            in_table = False
        elif tok.type == "inline" and tok.children:
            line_no = (tok.map[0] + 1) if tok.map else 0
            for child in _walk_inline_tokens(tok.children):
                if child.type == "link_open":
                    href = child.attrGet("href")
                    if href:
                        links.add(str(href))
                elif child.type == "code_inline":
                    code_inlines.add(child.content)
                elif child.type == "text":
                    content = child.content
                    prose_chunks.append(content)
                    # Check bare URLs in text
                    for m in URL_RE.findall(content):
                        links.add(m.rstrip(".,;:"))
                    # CommonMark broken emphasis detection: literal **, __, or *...* in rendered text
                    if "**" in content or "__" in content or ORPHAN_ITALIC_RE.search(content):
                        orphan_emphasis.append((line_no, content.strip()[:100]))

    return {
        "headings": headings,
        "fences": fences,
        "tables": tables,
        "links": links,
        "code_inlines": code_inlines,
        "prose": "\n".join(prose_chunks),
        "orphan_emphasis": orphan_emphasis,
    }


def _strip_shell_comments(code: str, lang: str) -> list[str]:
    """Return non-comment, non-empty normalized code lines for integrity checks."""
    out: list[str] = []
    comment_prefix = "//" if lang in ("bt", "bpftrace", "c", "js", "ts") else "#"
    for raw in code.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith(comment_prefix):
            continue
        # Strip inline trailing comments for bash/sh/yaml/ini/conf
        if lang in ("bash", "sh", "shell", "yaml", "yml", "ini", "conf", "toml"):
            # Only strip `# ...` preceded by whitespace and outside quotes (best-effort)
            in_s = in_d = False
            cut = None
            for idx, ch in enumerate(line):
                if ch == "'" and not in_d:
                    in_s = not in_s
                elif ch == '"' and not in_s:
                    in_d = not in_d
                elif ch == "#" and not in_s and not in_d and idx > 0 and line[idx - 1].isspace():
                    cut = idx
                    break
            if cut is not None:
                line = line[:cut].rstrip()
        if line:
            out.append(line)
    return out


def lint_markdown_pair(
    en_path: Path,
    ko_path: Path,
    repo_root: Path,
    md: MarkdownIt,
    avoid_pairs: list[tuple[str, str]],
    issues: list[Issue],
) -> None:
    rel = str(ko_path.relative_to(repo_root))
    ko_text = ko_path.read_text(encoding="utf-8")
    en_text = en_path.read_text(encoding="utf-8")

    if not HANGUL_RE.search(ko_text):
        issues.append(Issue("ERROR", rel, "no_hangul", "한국어 텍스트가 감지되지 않았습니다."))
        return

    en_s = _extract_md_structure(md, en_text)
    ko_s = _extract_md_structure(md, ko_text)

    # 1. CommonMark orphan emphasis (** / __) in rendered text tokens
    for line_no, snippet in ko_s["orphan_emphasis"]:
        issues.append(
            Issue(
                "ERROR",
                f"{rel}:{line_no}",
                "broken_commonmark_emphasis",
                f"markdown-it-py 렌더링 후 고아 강조 기호(** 또는 __) 잔존: {snippet!r}",
            )
        )

    # 2. Heading hierarchy parity
    if en_s["headings"] != ko_s["headings"]:
        issues.append(
            Issue(
                "ERROR",
                rel,
                "heading_mismatch",
                f"헤딩 구조 불일치: EN={en_s['headings']} vs KO={ko_s['headings']}",
            )
        )

    # 3. Table structure parity (columns AND rows)
    if en_s["tables"] != ko_s["tables"]:
        issues.append(
            Issue(
                "ERROR",
                rel,
                "table_mismatch",
                f"표 구조(열, 행) 불일치: EN={en_s['tables']} vs KO={ko_s['tables']}",
            )
        )

    # 4. Code fence count, language & Class A/B/C integrity
    en_fences = en_s["fences"]
    ko_fences = ko_s["fences"]
    if len(en_fences) != len(ko_fences):
        issues.append(
            Issue(
                "ERROR",
                rel,
                "fence_count_mismatch",
                f"코드 블록 개수 불일치: EN={len(en_fences)} vs KO={len(ko_fences)}",
            )
        )
    else:
        for idx, ((en_lang, en_body), (ko_lang, ko_body)) in enumerate(
            zip(en_fences, ko_fences), 1
        ):
            if en_lang != ko_lang:
                issues.append(
                    Issue(
                        "ERROR",
                        rel,
                        "fence_lang_mismatch",
                        f"코드 블록 #{idx} 언어 불일치: EN={en_lang!r} vs KO={ko_lang!r}",
                    )
                )
            if en_body == ko_body:
                continue
            # Class C: ASCII diagram text block with box drawing (East Asian display-width aware)
            if en_lang in ("text", "") and BOX_DRAW_RE.search(en_body):
                en_pipes = [_pipe_display_columns(ln) for ln in en_body.splitlines()]
                ko_pipes = [_pipe_display_columns(ln) for ln in ko_body.splitlines()]
                if en_pipes != ko_pipes:
                    issues.append(
                        Issue(
                            "ERROR",
                            rel,
                            "ascii_diagram_misaligned",
                            f"코드 블록 #{idx} ASCII 도해 세로선(│) 표시 폭 정렬이 깨졌습니다.",
                        )
                    )
                continue
            # Class C (flow): vertical ASCII flow diagram with standalone connector lines (`|`, `v`, `↓`)
            if en_lang in ("text", ""):
                en_lines = en_body.splitlines()
                en_conn = [i for i, ln in enumerate(en_lines) if FLOW_CONNECTOR_RE.match(ln)]
                if len(en_conn) >= 2:
                    ko_lines = ko_body.splitlines()
                    ko_conn = [i for i, ln in enumerate(ko_lines) if FLOW_CONNECTOR_RE.match(ln)]
                    if len(en_lines) != len(ko_lines) or en_conn != ko_conn:
                        issues.append(
                            Issue(
                                "ERROR",
                                rel,
                                "ascii_diagram_misaligned",
                                f"코드 블록 #{idx} ASCII 흐름도 구조(행 수/연결선)가 원문과 다릅니다.",
                            )
                        )
                    continue
            # Class B: shell/config code blocks where only comments may be translated
            if en_lang in ("bash", "sh", "shell", "yaml", "yml", "ini", "conf", "toml", "bt", "bpftrace"):
                en_code = _strip_shell_comments(en_body, en_lang)
                ko_code = _strip_shell_comments(ko_body, ko_lang)
                if en_code != ko_code:
                    issues.append(
                        Issue(
                            "ERROR",
                            rel,
                            "code_block_modified",
                            f"코드 블록 #{idx}({en_lang})의 비주석 명령/코드가 원문과 다릅니다.",
                        )
                    )
            else:
                # Class A: plain text/output capture — allow only if EN had placeholder comments or exact match
                if en_lang in ("text", "") and "<" in en_body and ">" in en_body and en_body.count("\n") <= 8:
                    # e.g. expected file structure template `USER: <value>` — must stay identical!
                    issues.append(
                        Issue(
                            "ERROR",
                            rel,
                            "template_block_modified",
                            f"코드 블록 #{idx} 템플릿이 원문과 다릅니다 (플레이스홀더/키는 원문 불변).",
                        )
                    )
                else:
                    issues.append(
                        Issue(
                            "ERROR",
                            rel,
                            "output_block_modified",
                            f"Class A 출력 블록 #{idx}({en_lang or 'plain'})가 원문과 다릅니다.",
                        )
                    )

    # 5. Links parity
    missing_links = sorted(en_s["links"] - ko_s["links"])
    extra_links = sorted(ko_s["links"] - en_s["links"])
    if missing_links:
        issues.append(
            Issue("ERROR", rel, "missing_links", f"원문 링크 누락: {missing_links}")
        )
    if extra_links:
        issues.append(
            Issue("WARN", rel, "extra_links", f"원문에 없는 링크 추가됨: {extra_links}")
        )

    # 6. Technical inline code preservation
    en_tech = {c for c in en_s["code_inlines"] if TECH_CODE_RE.match(c)}
    ko_all_code = ko_s["code_inlines"]
    missing_tech = sorted(en_tech - ko_all_code)
    if missing_tech:
        issues.append(
            Issue(
                "ERROR",
                rel,
                "missing_tech_inline_code",
                f"핵심 인라인 코드 토큰 누락/변형: {missing_tech}",
            )
        )

    # 7. Binary unit preservation (GiB/MiB/KiB/TiB must not silently become GB/MB)
    en_units = set(UNIT_RE.findall(en_s["prose"]))
    ko_units = set(UNIT_RE.findall(ko_s["prose"]))
    missing_units = sorted(en_units - ko_units)
    if missing_units:
        issues.append(
            Issue(
                "ERROR",
                rel,
                "binary_unit_lost",
                f"이진 단위({missing_units})가 누락되거나 십진 단위(GB/MB)로 변형되었습니다.",
            )
        )

    # 8. Glossary avoid terms (prose only)
    check_avoid_terms(ko_s["prose"], avoid_pairs, rel, issues)


def lint_meta_ko(
    repo_root: Path, avoid_pairs: list[tuple[str, str]], issues: list[Issue]
) -> None:
    meta_ko_path = repo_root / "meta.ko.yml"
    if not meta_ko_path.is_file():
        return
    rel = "meta.ko.yml"
    try:
        data = yaml.safe_load(meta_ko_path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        issues.append(Issue("ERROR", rel, "yaml_invalid", str(exc)))
        return
    if not isinstance(data, dict):
        issues.append(Issue("ERROR", rel, "yaml_not_dict", "루트가 YAML 딕셔너리가 아닙니다."))
        return

    unknown_top = set(data.keys()) - KNOWN_META_LANG_KEYS
    if unknown_top:
        issues.append(Issue("ERROR", rel, "unknown_key", f"허용되지 않은 최상위 키: {sorted(unknown_top)}"))

    repo_sec = data.get("repo") or {}
    if isinstance(repo_sec, dict):
        unknown_repo = set(repo_sec.keys()) - KNOWN_META_REPO_KEYS
        if unknown_repo:
            issues.append(Issue("ERROR", rel, "unknown_key", f"repo 허용 외 키: {sorted(unknown_repo)}"))
        for k in ("title", "description"):
            if k in repo_sec:
                check_avoid_terms(str(repo_sec[k]), avoid_pairs, rel, issues)

    base_meta = yaml.safe_load((repo_root / "meta.yml").read_text(encoding="utf-8")) or {}
    base_ids = {str(s.get("id")) for s in (base_meta.get("sections") or [])}
    seen_ids: set[str] = set()
    for sec in data.get("sections") or []:
        if not isinstance(sec, dict):
            issues.append(Issue("ERROR", rel, "section_not_dict", "sections 항목이 딕셔너리가 아닙니다."))
            continue
        unknown_s = set(sec.keys()) - KNOWN_META_SECTION_KEYS
        if unknown_s:
            issues.append(Issue("ERROR", rel, "unknown_key", f"sections 허용 외 키: {sorted(unknown_s)}"))
        sid = str(sec.get("id", ""))
        if sid not in base_ids:
            issues.append(Issue("ERROR", rel, "unknown_section_id", f"meta.yml에 없는 section id: {sid!r}"))
        seen_ids.add(sid)
        for k in ("title", "description"):
            if k in sec:
                check_avoid_terms(str(sec[k]), avoid_pairs, rel, issues)
    missing_ids = sorted(base_ids - seen_ids)
    if missing_ids:
        issues.append(Issue("ERROR", rel, "missing_sections", f"누락된 섹션 번역: {missing_ids}"))


def lint_lab_ko_yaml(
    lab_dir: Path,
    repo_root: Path,
    max_title_chars: int,
    avoid_pairs: list[tuple[str, str]],
    doc_url_en_map: dict[str, str],
    issues: list[Issue],
) -> None:
    ko_yaml = lab_dir / "lab.ko.yaml"
    if not ko_yaml.is_file():
        return
    rel = str(ko_yaml.relative_to(repo_root))
    base = yaml.safe_load((lab_dir / "lab.yaml").read_text(encoding="utf-8")) or {}
    try:
        data = yaml.safe_load(ko_yaml.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        issues.append(Issue("ERROR", rel, "yaml_invalid", str(exc)))
        return
    if not isinstance(data, dict):
        issues.append(Issue("ERROR", rel, "yaml_not_dict", "루트가 YAML 딕셔너리가 아닙니다."))
        return

    unknown = set(data.keys()) - KNOWN_LAB_LANG_KEYS
    if unknown:
        issues.append(Issue("ERROR", rel, "unknown_key", f"lab.ko.yaml 허용 외 키: {sorted(unknown)}"))

    if "id" in data and data["id"] != base.get("id"):
        issues.append(Issue("ERROR", rel, "id_mismatch", f"id 불일치: {data['id']!r} != {base.get('id')!r}"))

    title = str(data.get("title", "")).strip()
    desc = str(data.get("description", "")).strip()
    if not title or not HANGUL_RE.search(title):
        issues.append(Issue("ERROR", rel, "missing_ko_title", "한국어 title이 비어 있거나 한글이 없습니다."))
    elif len(title) > max_title_chars:
        issues.append(
            Issue("WARN", rel, "long_title", f"title 길이 {len(title)}자 (권장 <= {max_title_chars}자): {title}")
        )
    if not desc or not HANGUL_RE.search(desc):
        issues.append(Issue("ERROR", rel, "missing_ko_description", "한국어 description이 비어 있거나 한글이 없습니다."))

    if "doc_url" in data:
        url = str(data["doc_url"])
        if not url.startswith(("http://", "https://")):
            issues.append(Issue("ERROR", rel, "invalid_doc_url", f"doc_url 스킴 오류: {url!r}"))
    else:
        base_doc_url = str(base.get("doc_url", ""))
        expected_en = doc_url_en_map.get(base_doc_url)
        if expected_en:
            issues.append(
                Issue(
                    "WARN",
                    rel,
                    "missing_en_doc_url",
                    f"영문 가이드 매핑이 존재하지만 doc_url이 누락되었습니다 -> {expected_en}",
                )
            )

    for crit in data.get("criteria") or []:
        if isinstance(crit, dict):
            u_c = set(crit.keys()) - KNOWN_CRITERIA_LANG_KEYS
            if u_c:
                issues.append(Issue("ERROR", rel, "unknown_key", f"criteria 허용 외 키: {sorted(u_c)}"))

    check_avoid_terms(f"{title}\n{desc}", avoid_pairs, rel, issues)


def lint_hints_yaml(
    lab_dir: Path,
    repo_root: Path,
    avoid_pairs: list[tuple[str, str]],
    issues: list[Issue],
    require_ko: bool = False,
) -> None:
    hf = lab_dir / "challenge" / "hints.yaml"
    if not hf.is_file():
        return
    rel = str(hf.relative_to(repo_root))
    try:
        data = yaml.safe_load(hf.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        issues.append(Issue("ERROR", rel, "yaml_invalid", str(exc)))
        return
    hints = (data or {}).get("hints") or []
    ko_present = [bool(h.get("text_ko")) for h in hints]
    if not any(ko_present):
        if require_ko:
            issues.append(Issue("ERROR", rel, "missing_text_ko", "힌트에 text_ko가 아직 번역되지 않았습니다."))
        return
    if not all(ko_present):
        issues.append(Issue("ERROR", rel, "partial_text_ko", "일부 힌트에만 text_ko가 존재합니다 (전체 번역 필요)."))

    for idx, h in enumerate(hints, 1):
        val = h.get("text_ko")
        if not isinstance(val, str) or not val.strip():
            continue
        try:
            decoded = base64.b64decode(val, validate=True).decode("utf-8")
        except (binascii.Error, UnicodeDecodeError, ValueError) as exc:
            issues.append(Issue("ERROR", rel, "invalid_base64", f"힌트 #{idx} Base64 디코딩 실패: {exc}"))
            continue
        if not HANGUL_RE.search(decoded):
            issues.append(Issue("ERROR", rel, "hint_no_hangul", f"힌트 #{idx}에 한글이 없습니다."))
        if "VOTRE" in decoded:
            issues.append(Issue("ERROR", rel, "hint_french_leftover", f"힌트 #{idx}에 프랑스어 잔재 'VOTRE' 포함."))
        check_avoid_terms(decoded, avoid_pairs, f"{rel}#hint{idx}", issues)


def _normalize_dynamic_expr(node: ast.AST) -> str:
    """Unparse a dynamic expression while normalizing localized fallback string literals."""

    class _Norm(ast.NodeTransformer):
        def visit_BoolOp(self, n: ast.BoolOp) -> ast.AST:
            if isinstance(n.op, ast.Or):
                new_vals = [
                    ast.Constant(value="<STR>")
                    if isinstance(v, ast.Constant) and isinstance(v.value, str)
                    else self.visit(v)
                    for v in n.values
                ]
                return ast.copy_location(ast.BoolOp(op=n.op, values=new_vals), n)
            return self.generic_visit(n)

        def visit_IfExp(self, n: ast.IfExp) -> ast.AST:
            test = self.visit(n.test)
            body = (
                ast.Constant(value="<STR>")
                if isinstance(n.body, ast.Constant) and isinstance(n.body.value, str)
                else self.visit(n.body)
            )
            orelse = (
                ast.Constant(value="<STR>")
                if isinstance(n.orelse, ast.Constant) and isinstance(n.orelse.value, str)
                else self.visit(n.orelse)
            )
            return ast.copy_location(ast.IfExp(test=test, body=body, orelse=orelse), n)

    cloned = _Norm().visit(ast.parse(ast.unparse(node), mode="eval").body)
    return ast.unparse(cloned)


def _extract_dynamic_exprs(node: ast.AST) -> set[str]:
    """Extract all dynamic Python expressions in a message() arg (f-strings, BinOp, IfExp)."""
    exprs: set[str] = set()

    def visit(n: ast.AST) -> None:
        if isinstance(n, ast.Constant):
            return
        if isinstance(n, ast.JoinedStr):
            for v in n.values:
                if isinstance(v, ast.FormattedValue):
                    exprs.add(_normalize_dynamic_expr(v.value))
            return
        if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add):
            visit(n.left)
            visit(n.right)
            return
        if isinstance(n, ast.IfExp):
            exprs.add(_normalize_dynamic_expr(n.test))
            visit(n.body)
            visit(n.orelse)
            return
        exprs.add(_normalize_dynamic_expr(n))

    visit(node)
    return exprs


def _extract_string_literals(node: ast.AST) -> list[str]:
    lits: list[str] = []
    for sub in ast.walk(node):
        if isinstance(sub, ast.Constant) and isinstance(sub.value, str):
            lits.append(sub.value)
    return lits


def _check_fstring_particles(node: ast.AST, loc: str, issues: list[Issue]) -> None:
    """Flag Korean particles directly attached after dynamic f-string `{expr}`."""
    for sub in ast.walk(node):
        if isinstance(sub, ast.JoinedStr):
            src = ast.unparse(sub)
            if DYNAMIC_PARTICLE_RE.search(src):
                issues.append(
                    Issue(
                        "WARN",
                        loc,
                        "fstring_particle_risk",
                        f"동적 f-string 변수 직후 받침 의존 조사 감지 — 어순 조정 권장: {src[:110]}",
                    )
                )


def lint_python_messages_file(
    py_path: Path,
    repo_root: Path,
    avoid_pairs: list[tuple[str, str]],
    issues: list[Issue],
    require_ko: bool = False,
) -> None:
    if not py_path.is_file():
        return
    rel = str(py_path.relative_to(repo_root))
    src = py_path.read_text(encoding="utf-8")
    try:
        tree = ast.parse(src, filename=rel)
    except SyntaxError as exc:
        issues.append(Issue("ERROR", rel, "python_syntax_error", str(exc)))
        return

    calls: list[ast.Call] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            fn = node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, "id", "")
            if fn == "message":
                calls.append(node)

    ko_flags = [any(kw.arg == "ko" for kw in c.keywords) for c in calls]
    if not any(ko_flags):
        if require_ko:
            issues.append(Issue("ERROR", rel, "missing_ko_messages", f"message() {len(calls)}건에 ko= 인자가 없습니다."))
        return
    if not all(ko_flags):
        missing_lines = [c.lineno for c, has in zip(calls, ko_flags) if not has]
        issues.append(
            Issue(
                "ERROR",
                rel,
                "partial_ko_messages",
                f"일부 message() 호출에 ko= 누락 (줄: {missing_lines})",
            )
        )

    for call in calls:
        kw_map = {kw.arg: kw.value for kw in call.keywords if kw.arg}
        en_node = kw_map.get("en")
        ko_node = kw_map.get("ko")
        if en_node is None or ko_node is None:
            continue
        loc = f"{rel}:{call.lineno}"
        en_exprs = _extract_dynamic_exprs(en_node)
        ko_exprs = _extract_dynamic_exprs(ko_node)
        if en_exprs != ko_exprs:
            issues.append(
                Issue(
                    "ERROR",
                    loc,
                    "dynamic_expr_mismatch",
                    f"동적 표현식(f-string/BinOp/IfExp) 불일치: EN={sorted(en_exprs)} vs KO={sorted(ko_exprs)}",
                )
            )
        ko_text = " ".join(_extract_string_literals(ko_node))
        if not HANGUL_RE.search(ko_text):
            issues.append(Issue("ERROR", loc, "ko_message_no_hangul", "ko= 메시지에 한글이 없습니다."))
        check_avoid_terms(ko_text, avoid_pairs, loc, issues)
        _check_fstring_particles(ko_node, loc, issues)


def lint_test_functional(
    lab_dir: Path,
    repo_root: Path,
    avoid_pairs: list[tuple[str, str]],
    issues: list[Issue],
    require_ko: bool = False,
) -> None:
    lint_python_messages_file(
        lab_dir / "challenge" / "tests" / "test_functional.py",
        repo_root,
        avoid_pairs,
        issues,
        require_ko=require_ko,
    )


def lint_root_readme_ko(
    repo_root: Path,
    md: MarkdownIt,
    avoid_pairs: list[tuple[str, str]],
    issues: list[Issue],
) -> None:
    ko_p = repo_root / "README.ko.md"
    if not ko_p.is_file():
        return
    rel = "README.ko.md"
    ko_text = ko_p.read_text(encoding="utf-8")
    if not HANGUL_RE.search(ko_text):
        issues.append(Issue("ERROR", rel, "no_hangul", "한국어 텍스트가 감지되지 않았습니다."))
        return
    ko_s = _extract_md_structure(md, ko_text)
    for line_no, snippet in ko_s["orphan_emphasis"]:
        issues.append(
            Issue(
                "ERROR",
                f"{rel}:{line_no}",
                "broken_commonmark_emphasis",
                f"markdown-it-py 렌더링 후 고아 강조 기호(**, __, *) 잔존: {snippet!r}",
            )
        )
    check_avoid_terms(ko_s["prose"], avoid_pairs, rel, issues)


def discover_labs(repo_root: Path) -> list[tuple[str, Path]]:
    labs: list[tuple[str, Path]] = []
    for ly in sorted((repo_root / "labs").rglob("lab.yaml")):
        data = yaml.safe_load(ly.read_text(encoding="utf-8")) or {}
        lab_id = str(data.get("id") or ly.parent.name)
        labs.append((lab_id, ly.parent))
    return labs


def main() -> int:
    parser = argparse.ArgumentParser(description="Korean localization QA linter for dsoxlab catalogs.")
    parser.add_argument("--labs", nargs="*", help="Limit checks to specific lab IDs.")
    parser.add_argument(
        "--strict-completeness",
        action="store_true",
        help="Fail if selected labs are missing any Korean translation files/fields (including README.ko.md).",
    )
    parser.add_argument(
        "--phase1-completeness",
        action="store_true",
        help="Fail if selected labs are missing Phase 1 core files (lab.ko.yaml, challenge/README.ko.md, hints text_ko, test ko=).",
    )
    parser.add_argument("--fail-on-warn", action="store_true", help="Treat WARN as ERROR.")
    args = parser.parse_args()

    repo_root = find_repo_root(Path.cwd())
    glossary = load_glossary(repo_root)
    avoid_pairs = collect_avoid_terms(glossary)
    doc_url_en_map = load_doc_url_en(repo_root)
    max_title_chars = int((glossary.get("style") or {}).get("max_title_chars", 42))
    md = MarkdownIt("commonmark").enable("table")

    issues: list[Issue] = []
    selected = set(args.labs) if args.labs else None
    lint_meta_ko(repo_root, avoid_pairs, issues)
    if selected is None:
        lint_root_readme_ko(repo_root, md, avoid_pairs, issues)
        lint_python_messages_file(
            repo_root / "conftest.py",
            repo_root,
            avoid_pairs,
            issues,
            require_ko=args.strict_completeness or args.phase1_completeness,
        )

    all_labs = discover_labs(repo_root)
    checked_labs = 0
    ko_labs = 0

    for lab_id, lab_dir in all_labs:
        if selected is not None and lab_id not in selected:
            continue
        checked_labs += 1
        has_any_ko = any(
            (lab_dir / p).is_file()
            for p in ("lab.ko.yaml", "README.ko.md", "challenge/README.ko.md")
        )
        if has_any_ko:
            ko_labs += 1

        req_files: tuple[str, ...] = ()
        if args.strict_completeness:
            req_files = ("lab.ko.yaml", "README.ko.md", "challenge/README.ko.md")
        elif args.phase1_completeness:
            req_files = ("lab.ko.yaml", "challenge/README.ko.md")

        for req in req_files:
            if not (lab_dir / req).is_file():
                issues.append(
                    Issue(
                        "ERROR",
                        str((lab_dir / req).relative_to(repo_root)),
                        "missing_file",
                        "필수 한국어 번역 파일이 누락되었습니다.",
                    )
                )

        lint_lab_ko_yaml(lab_dir, repo_root, max_title_chars, avoid_pairs, doc_url_en_map, issues)

        for en_rel, ko_rel in (
            ("README.md", "README.ko.md"),
            ("challenge/README.md", "challenge/README.ko.md"),
        ):
            ko_p = lab_dir / ko_rel
            en_p = lab_dir / en_rel
            if ko_p.is_file() and en_p.is_file():
                lint_markdown_pair(en_p, ko_p, repo_root, md, avoid_pairs, issues)

        require_core = args.strict_completeness or args.phase1_completeness
        lint_hints_yaml(lab_dir, repo_root, avoid_pairs, issues, require_ko=require_core)
        lint_test_functional(lab_dir, repo_root, avoid_pairs, issues, require_ko=require_core)

    errors = [i for i in issues if i.severity == "ERROR"]
    warns = [i for i in issues if i.severity == "WARN"]

    for item in issues:
        print(item.format())

    print(
        f"\n[lint_ko] checked {checked_labs} lab(s) ({ko_labs} with Korean files): "
        f"{len(errors)} error(s), {len(warns)} warning(s)."
    )
    if errors or (args.fail_on_warn and warns):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
