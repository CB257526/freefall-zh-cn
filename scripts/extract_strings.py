#!/usr/bin/env python3
"""Scan Freefall sources and build the English string inventory for zh-Hans translation.

Usage:
    python3 scripts/extract_strings.py                # scan + write inventory only
    python3 scripts/extract_strings.py --init-dicts   # also seed/update dict shards (never overwrites translations)
"""

from __future__ import annotations

import argparse
import ast
import json
import plistlib
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common
import swift_text as st

LITERAL_CALLS = [
    "Text", "Button", "Label", "Toggle", "Picker", "LabeledContent", "TextField",
    "SecureField", "Section", "confirmationDialog", "FormHeader",
]
LITERAL_DOT_CALLS = ["help", "accessibilityLabel", "accessibilityHint", "accessibilityValue"]

UI_APP_FILES = [
    "main.swift", "AppState.swift", "AppState+FirstModel.swift", "AppState+Report.swift", "AppNotesModel.swift",
    "ChatGPTPlanOption.swift", "Components.swift", "HistoryView.swift", "OnboardingAgentStep.swift",
    "OnboardingArt.swift", "OnboardingStyle.swift", "OnboardingView.swift", "OnboardingVoiceStep.swift",
    "PopoverView.swift", "SettingsView.swift", "ShareView.swift", "ShortcutRecorder.swift", "SpeechModel.swift",
    "UpdateController.swift",
]
CLIENT_FILES = [
    "Companion.swift", "BrainProcess.swift", "ClientSession.swift", "LiveSupport.swift", "Executor.swift",
    "UI/BuddyModel.swift", "UI/BuddyViews.swift", "UI/DemoStage.swift", "UI/DrawLayer.swift",
    "UI/DrawOverlay.swift", "UI/Overlay.swift", "UI/Theme.swift",
]
CORE_FILES = [
    "AgentAccounts.swift", "BrainLaunch.swift", "ChatGPTPlan.swift", "Companion.swift", "CompanionNotice.swift",
    "Disclosure.swift", "InputReadiness.swift", "KeyCheck.swift", "ModelChoice.swift", "Onboarding.swift",
    "Safety.swift", "Shortcuts.swift", "SpeechInstall.swift", "UpdateCheck.swift", "UpdateInstall.swift",
]
CORE_LINE_RANGES = {
    "Protocol.swift": (150, 185),  # LocalSpeechModel names/notes
}
PY_FILES = [
    "src/freefall/server/session.py",
    "src/freefall/server/__init__.py",
    "src/freefall/providers/base.py",
    "src/freefall/audio/stt.py",
    "src/freefall/update.py",
]


def _find_line(text: str, needle: str) -> int:
    idx = text.find(needle)
    return 0 if idx < 0 else text.count("\n", 0, idx) + 1


def _range_mapper(text: str, markers: list[tuple[str, str]]):
    points = sorted(((_find_line(text, m), shard) for m, shard in markers if _find_line(text, m) > 0),
                    key=lambda x: x[0])

    def pick(line: int, default: str) -> str:
        chosen = default
        for start, shard in points:
            if line >= start:
                chosen = shard
            else:
                break
        return chosen

    return pick


def _settings_pick(text: str):
    markers = [
        ("var general", "settings-general.json"),
        ("var safetySection", "settings-safety-privacy.json"),
        ("var brainSection", "settings-models.json"),
        ("var models", "settings-models.json"),
        ("var safety", "settings-safety-privacy.json"),
        ("var privacy", "settings-safety-privacy.json"),
        ("var shortcuts", "settings-shortcuts-about.json"),
        ("var voice", "settings-voice.json"),
        ("var startupSection", "settings-general.json"),
        ("var memorySection", "settings-safety-privacy.json"),
        ("var appNotesSection", "settings-safety-privacy.json"),
        ("var about", "settings-shortcuts-about.json"),
    ]
    return _range_mapper(text, markers)


def _onboarding_pick(text: str):
    markers = [
        ("var shareStep", "onboarding-share-permissions.json"),
        ("var permissionsStep", "onboarding-share-permissions.json"),
        ("var practiceStep", "onboarding-practice.json"),
        ("var hero", "onboarding-practice.json"),
    ]
    return _range_mapper(text, markers)


def _shard_for(rel: str, line: int, kind: str, pickers: dict) -> str:
    name = Path(rel).name
    if rel.endswith("FreefallApp/SettingsView.swift") and "settings" in pickers:
        return pickers["settings"](line, "settings-general.json")
    if rel.endswith("FreefallApp/OnboardingView.swift") and "onboarding" in pickers:
        return pickers["onboarding"](line, "onboarding-agent.json")
    return common.shard_for_path(rel, line, kind)


def _add_entry(entries: dict, key: str, kind: str, rel: str, line: int, shard: str, **extra) -> None:
    eid = (kind, key)
    if eid not in entries:
        entries[eid] = {
            "key": key, "kind": kind, "shard": shard, "sources": [],
            "interpolated": False, "needs_runtime_verify": False,
        }
    e = entries[eid]
    src = {"file": rel, "line": line}
    if src not in e["sources"]:
        e["sources"].append(src)
    for k, v in extra.items():
        if v:
            e[k] = v


def scan_swift_file(rel: str, text: str, entries: dict, templates: dict, pickers: dict) -> None:
    # 1. SwiftUI literal call sites -> Localizable.strings keys
    for call in st.iter_calls(text, LITERAL_CALLS) + st.iter_dot_calls(text, LITERAL_DOT_CALLS):
        parts, _, _ = st.split_top_level(call["arg"])
        first = parts[0] if parts else ""
        lit = st.single_literal_arg(first)
        if not lit:
            continue
        raw, _ = lit
        line = st.line_at(text, call["open"])
        if st.has_interpolation(raw):
            key = st.literal_key(raw)
            if not re.search(r"[A-Za-z]", key):
                continue
            shard = _shard_for(rel, line, "literal", pickers)
            _add_entry(entries, key, "literal", rel, line, shard, interpolated=True, needs_runtime_verify=True)
        else:
            key = st.decode_escapes(raw).strip()
            if not common.looks_like_ui_text(key) or len(key) > 700:
                continue
            shard = _shard_for(rel, line, "literal", pickers)
            _add_entry(entries, key, "literal", rel, line, shard)

    # 2. All other string literals -> dynamic keys / templates
    literal_raw_by_start = {}
    for call in st.iter_calls(text, LITERAL_CALLS) + st.iter_dot_calls(text, LITERAL_DOT_CALLS):
        parts, _, _ = st.split_top_level(call["arg"])
        first = (parts[0] if parts else "").strip()
        lit = st.single_literal_arg(first)
        if lit:
            literal_raw_by_start[first] = lit[0]

    for lit in st.scan_literals(text):
        raw = lit["raw"]
        line = lit["line"]
        if lit.get("multiline"):
            continue
        if raw in literal_raw_by_start:
            continue  # already captured as a literal key
        if st.has_interpolation(raw):
            parts = st.split_template(raw)
            text_only = "".join(v for k, v in parts if k == "text")
            if len(text_only.strip()) < 3 or not re.search(r"[A-Za-z]{2,}", text_only):
                continue
            if text_only.strip().startswith(("/", "~", "http", "ws://", "wss://", "FREEFALL_")):
                continue
            pattern, repl = st.template_regex(raw)
            tid = pattern
            if tid not in templates:
                shard = _shard_for(rel, line, "dynamic", pickers)
                templates[tid] = {
                    "pattern": pattern, "suggested_replacement": repl,
                    "example_source": "\\(" + "..." + ")" if False else st.literal_value(raw),
                    "raw_template": raw, "shard": shard,
                    "sources": [{"file": rel, "line": line}],
                }
            else:
                src = {"file": rel, "line": line}
                if src not in templates[tid]["sources"]:
                    templates[tid]["sources"].append(src)
            continue
        val = st.decode_escapes(raw).strip()
        if not common.looks_like_ui_text(val):
            continue
        shard = _shard_for(rel, line, "dynamic", pickers)
        _add_entry(entries, val, "dynamic", rel, line, shard)


def _py_template(node: ast.JoinedStr) -> tuple[str, list[str]]:
    """Return a regex pattern and example-ish text for an f-string."""
    parts: list[str] = ["^"]
    n = 0
    for v in node.values:
        if isinstance(v, ast.Constant) and isinstance(v.value, str):
            parts.append(re.escape(v.value))
        else:
            n += 1
            parts.append("(.+?)")
    parts.append("$")
    return "".join(parts), []


PY_SKIP_MARKERS = ("<<<", ">>>", "Client state (untrusted)", "Earlier in this conversation",
                   "Earlier tasks in this conversation", "- User asked:", "; result:", "; you answered:",
                   "provider warm-up", "frame guard", "guard refresh", "refused live.", "refused run_task",
                   "control-", "not running (", "answers at ", "STT HTTP", "bad local speech", "local speech-to-text",
                   "gemini:", "no API key for STT", "not finished (", "task ", "push to talk:",
                   "Heard stop.", "Invalid event or busy session")


def _iter_python_strings_in(node):
    """Yield string constants / f-strings inside an AST subtree (skipping nested function defs)."""
    for child in ast.walk(node):
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)) and child is not node:
            continue
        if isinstance(child, ast.Constant) and isinstance(child.value, str):
            yield child
        elif isinstance(child, ast.JoinedStr):
            yield child


def scan_python_file(rel: str, text: str, entries: dict, templates: dict) -> None:
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return

    doc_nodes = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            if node.body and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant) \
                    and isinstance(node.body[0].value.value, str):
                doc_nodes.add(id(node.body[0].value))

    selected: list[ast.AST] = []
    if rel.endswith("providers/base.py"):
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == "next_step":
                selected.extend(_iter_python_strings_in(node))
    elif rel.endswith("audio/stt.py"):
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                low = node.value.lower()
                if any(k in low for k in ("speech", "whisper", "transcri", "audio", "no key", "too long", "refused")):
                    selected.append(node)
            elif isinstance(node, ast.JoinedStr):
                low = ast.unparse(node).lower() if hasattr(ast, "unparse") else ""
                if any(k in low for k in ("speech", "whisper", "transcri", "audio", "no key", "too long", "refused")):
                    selected.append(node)
    else:
        # session.py / server/__init__.py: strings inside emit(...) calls (and exception messages passed to emit)
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                fn = node.func
                is_emit = (isinstance(fn, ast.Attribute) and fn.attr == "emit") or \
                          (isinstance(fn, ast.Name) and fn.id in ("InstantError",))
                if is_emit:
                    for sub in _iter_python_strings_in(node):
                        selected.append(sub)

    seen_ids = set()
    for node in selected:
        if id(node) in seen_ids:
            continue
        seen_ids.add(id(node))
        line = getattr(node, "lineno", 0)
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            if id(node) in doc_nodes:
                continue
            val = node.value.strip()
            if not common.looks_like_ui_text(val):
                continue
            if any(m in val for m in PY_SKIP_MARKERS):
                continue
            if len(val) < 3:
                continue
            shard = common.shard_for_path(rel, line, "dynamic")
            _add_entry(entries, val, "dynamic", rel, line, shard)
        elif isinstance(node, ast.JoinedStr):
            pattern, _ = _py_template(node)
            if not re.search(r"[A-Za-z]{3,}", pattern.replace("\\.", "")):
                continue
            unparsed = ast.unparse(node)[:300] if hasattr(ast, "unparse") else ""
            if any(m in unparsed for m in PY_SKIP_MARKERS):
                continue
            tid = pattern
            if tid not in templates:
                templates[tid] = {
                    "pattern": pattern, "suggested_replacement": "$1",
                    "example_source": unparsed,
                    "raw_template": unparsed,
                    "shard": common.shard_for_path(rel, line, "dynamic"),
                    "sources": [{"file": rel, "line": line}],
                }
            else:
                src = {"file": rel, "line": line}
                if src not in templates[tid]["sources"]:
                    templates[tid]["sources"].append(src)


def scan_info_plist(entries: dict) -> None:
    plist_path = common.REPO / "app/Resources/Freefall-Info.plist"
    if not plist_path.exists():
        return
    with plist_path.open("rb") as f:
        data = plistlib.load(f)
    for k, v in data.items():
        if isinstance(k, str) and k.endswith("UsageDescription") and isinstance(v, str):
            entries[("plist", k)] = {
                "key": k, "kind": "plist", "shard": common.INFO_PLIST_SHARD,
                "source_text": v.strip(), "sources": [{"file": "app/Resources/Freefall-Info.plist", "line": 0}],
                "interpolated": False, "needs_runtime_verify": False,
            }


def build_inventory() -> tuple[list[dict], list[dict]]:
    entries: dict = {}
    templates: dict = {}
    pickers: dict = {}

    app_root = common.REPO / "app/Sources"
    for name in UI_APP_FILES:
        p = app_root / "FreefallApp" / name
        if not p.exists():
            continue
        text = p.read_text(encoding="utf-8", errors="ignore")
        if name == "SettingsView.swift":
            pickers["settings"] = _settings_pick(text)
        if name == "OnboardingView.swift":
            pickers["onboarding"] = _onboarding_pick(text)
        scan_swift_file(common.rel_to_repo(p), text, entries, templates, pickers)

    for name in CLIENT_FILES:
        p = app_root / "FreefallClient" / name
        if not p.exists():
            continue
        scan_swift_file(common.rel_to_repo(p), p.read_text(encoding="utf-8", errors="ignore"), entries, templates, pickers)

    for name in CORE_FILES:
        p = app_root / "FreefallCore" / name
        if not p.exists():
            continue
        scan_swift_file(common.rel_to_repo(p), p.read_text(encoding="utf-8", errors="ignore"), entries, templates, pickers)

    for name, (lo, hi) in CORE_LINE_RANGES.items():
        p = app_root / "FreefallCore" / name
        if not p.exists():
            continue
        lines = p.read_text(encoding="utf-8", errors="ignore").splitlines()
        snippet = "\n".join(lines[lo - 1:hi])
        # offset line numbers by lo-1
        sub_entries: dict = {}
        scan_swift_file(common.rel_to_repo(p), snippet, sub_entries, templates, pickers)
        for e in sub_entries.values():
            for s in e["sources"]:
                s["line"] += lo - 1
            _add_entry(entries, e["key"], e["kind"], common.rel_to_repo(p), 0, e["shard"],
                       interpolated=e.get("interpolated"), needs_runtime_verify=e.get("needs_runtime_verify"))
            # replace sources with adjusted ones
            entries[(e["kind"], e["key"])]["sources"] = e["sources"]

    for rel in PY_FILES:
        p = common.REPO / rel
        if not p.exists():
            continue
        scan_python_file(rel, p.read_text(encoding="utf-8", errors="ignore"), entries, templates)

    scan_info_plist(entries)

    seed_path = Path(__file__).resolve().parent / "seed_keys.json"
    if seed_path.exists():
        seed = json.loads(seed_path.read_text(encoding="utf-8"))
        for item in seed.get("keys", []):
            k = item["key"]
            shard = item.get("shard", "popover-dynamic.json")
            _add_entry(entries, k, "dynamic", "scripts/seed_keys.json", 0, shard)

    # Deduplicate: literal wins over dynamic for the same key
    by_key: dict[str, dict] = {}
    for e in entries.values():
        k = e["key"]
        if k in by_key:
            old = by_key[k]
            if old["kind"] != "literal" and e["kind"] == "literal":
                e["sources"] = old["sources"] + e["sources"]
                by_key[k] = e
            else:
                for s in e["sources"]:
                    if s not in old["sources"]:
                        old["sources"].append(s)
                if e["kind"] == old["kind"] and e.get("interpolated"):
                    old["interpolated"] = True
        else:
            by_key[k] = e

    inv = sorted(by_key.values(), key=lambda e: (e["shard"], e["kind"], e["key"].lower()))
    tpl = sorted(templates.values(), key=lambda t: (t["shard"], t["pattern"]))
    return inv, tpl


def write_inventory(inv: list[dict], tpl: list[dict]) -> None:
    common.ensure_dirs()
    common.save_json(common.INVENTORY_JSON, {"entries": inv, "templates": tpl})
    common.save_json(common.TEMPLATES_JSON, {"templates": tpl})

    by_shard: dict[str, list[dict]] = defaultdict(list)
    for e in inv:
        by_shard[e["shard"]].append(e)

    lines: list[str] = []
    lines.append("# Freefall 英文文案清单（自动生成，勿手改）\n")
    lines.append(f"- 唯一键：{len(inv)}（literal {sum(1 for e in inv if e['kind'] == 'literal')} / "
                 f"dynamic {sum(1 for e in inv if e['kind'] == 'dynamic')} / plist {sum(1 for e in inv if e['kind'] == 'plist')}）")
    lines.append(f"- 动态模板：{len(tpl)}（见 `templates.md`，规则写入 `dicts/zh-Hans/dynamic-rules.json`）")
    lines.append(f"- 仓库：`{common.REPO}`\n")
    lines.append("| 分片 | 条数 | 说明 |")
    lines.append("|---|---:|---|")
    for shard in common.SHARDS + [common.INFO_PLIST_SHARD]:
        lines.append(f"| `{shard}` | {len(by_shard.get(shard, []))} | {common.SHARD_DESCRIPTIONS.get(shard, '')} |")
    lines.append("")
    for shard in common.SHARDS + [common.INFO_PLIST_SHARD]:
        items = by_shard.get(shard, [])
        lines.append(f"\n## {shard} ({len(items)})\n")
        for e in items:
            src = e["sources"][0] if e["sources"] else {"file": "?", "line": 0}
            preview = e["key"].replace("\n", " ").replace("|", "\\|")
            if len(preview) > 150:
                preview = preview[:147] + "..."
            flag = " (interpolated)" if e.get("interpolated") else ""
            lines.append(f"- `{src['file']}:{src['line']}` — {preview}{flag}")
    common.INVENTORY_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")

    tlines: list[str] = []
    tlines.append("# 动态文案模板（自动生成，供 `dynamic-rules.json` 使用）\n")
    tlines.append("每条模板含建议正则 `pattern`、占位替换 `suggested_replacement`（`$1`/`$2` 顺序对应捕获组）和来源。")
    tlines.append("翻译时把中文写进 `suggested_replacement` 对应位置，填入 `dynamic-rules.json` 的 `rules` 数组即可。\n")
    tlines.append("| # | 建议分片 | 来源 | 原文模板 | 建议正则 |")
    tlines.append("|---|---|---|---|---|")
    for i, t in enumerate(tpl, 1):
        src = t["sources"][0] if t["sources"] else {"file": "?", "line": 0}
        raw = t.get("raw_template", "").replace("\n", " ").replace("|", "\\|")
        pat = t["pattern"].replace("|", "\\|")
        tlines.append(f"| {i} | `{t['shard']}` | `{src['file']}:{src['line']}` | `{raw[:140]}` | `{pat[:160]}` |")
    common.TEMPLATES_MD.write_text("\n".join(tlines) + "\n", encoding="utf-8")


def init_dicts(inv: list[dict], tpl: list[dict]) -> None:
    common.ensure_dirs()
    # Ensure every shard exists.
    for shard in common.SHARDS:
        p = common.DICTS_DIR / shard
        if not p.exists():
            common.save_json(p, {})
    # info-plist
    plist_p = common.DICTS_DIR / common.INFO_PLIST_SHARD
    plist = common.load_json(plist_p, {})
    for e in inv:
        if e["kind"] == "plist":
            plist.setdefault(e["key"], e.get("source_text", e["key"]))
    common.save_json(plist_p, plist)

    # content shards
    for shard in common.SHARDS:
        p = common.DICTS_DIR / shard
        data = common.load_json(p, {})
        for e in inv:
            if e["kind"] in ("literal", "dynamic") and e["shard"] == shard:
                data.setdefault(e["key"], e["key"])
        common.save_json(p, data)

    rules_p = common.DICTS_DIR / common.RULES_FILE
    if not rules_p.exists():
        common.save_json(rules_p, {"rules": []})


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", help="path to the Freefall repository (default: ../freefall)")
    ap.add_argument("--init-dicts", action="store_true", help="seed missing dictionary keys (English identity)")
    args = ap.parse_args()
    if args.repo:
        common.REPO = Path(args.repo).resolve()

    if not (common.REPO / "app/Sources").exists():
        print(f"error: Freefall repo not found at {common.REPO}", file=sys.stderr)
        return 2

    inv, tpl = build_inventory()
    write_inventory(inv, tpl)
    if args.init_dicts:
        init_dicts(inv, tpl)

    counts = Counter(e["shard"] for e in inv)
    kinds = Counter(e["kind"] for e in inv)
    print(f"repo: {common.REPO}")
    print(f"inventory: {len(inv)} keys ({dict(kinds)}), {len(tpl)} templates")
    for shard in common.SHARDS + [common.INFO_PLIST_SHARD]:
        print(f"  {shard:38} {counts.get(shard, 0):4d}")
    print(f"wrote {common.INVENTORY_JSON}")
    print(f"wrote {common.INVENTORY_MD}")
    print(f"wrote {common.TEMPLATES_MD}")
    if args.init_dicts:
        print(f"seeded dicts in {common.DICTS_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
