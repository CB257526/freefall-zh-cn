#!/usr/bin/env python3
"""Static audit for the zh-Hans dictionary and injection anchors (no compilation).

    python3 scripts/audit.py              # validate structure/placeholders; report progress
    python3 scripts/audit.py --strict     # fail if anything is still untranslated / missing
    python3 scripts/audit.py --anchors    # also dry-run source patches + textwrap
    python3 scripts/audit.py --todo       # list untranslated keys by shard
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common

PLACEHOLDER_RE = re.compile(r"%(?:@|lld|ld|d|lf|\.\d+f|\.\d+lf|s)|%%")

# Terms that must match the glossary when present as standalone UI labels.
REQUIRED_TERMS = {
    "Settings": "设置",
    "General": "通用",
    "Voice": "语音",
    "Models": "模型",
    "Safety": "安全",
    "Shortcuts": "快捷键",
    "Privacy": "隐私",
    "About": "关于",
    "History": "历史",
    "Continue": "继续",
    "Cancel": "取消",
    "Save": "保存",
    "Retry": "重试",
    "Back": "返回",
    "Skip": "跳过",
    "Done": "完成",
    "Download": "下载",
    "Remove": "移除",
}


def placeholder_classes(s: str) -> list[str]:
    out: list[str] = []
    for m in PLACEHOLDER_RE.finditer(s):
        tok = m.group(0)
        if tok == "%%":
            continue
        if tok in ("%@", "%lld", "%ld", "%d"):
            out.append("arg")
        elif tok in ("%lf", "%s"):
            out.append("str")
        else:
            out.append("float")
    return out


def load_shards(errors: list[str]) -> dict[str, dict[str, str]]:
    shards: dict[str, dict[str, str]] = {}
    for name in common.SHARDS + [common.INFO_PLIST_SHARD]:
        p = common.DICTS_DIR / name
        if not p.exists():
            errors.append(f"missing dictionary file: {name}")
            shards[name] = {}
            continue
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except Exception as e:  # noqa: BLE001
            errors.append(f"{name}: invalid JSON: {e}")
            shards[name] = {}
            continue
        if not isinstance(data, dict):
            errors.append(f"{name}: top-level value must be an object")
            shards[name] = {}
            continue
        clean: dict[str, str] = {}
        for k, v in data.items():
            if not isinstance(k, str) or not isinstance(v, str):
                errors.append(f"{name}: non-string entry {k!r}")
                continue
            if not v.strip():
                errors.append(f"{name}: empty translation for {k!r}")
                continue
            clean[k] = v
        shards[name] = clean
    return shards


def audit(strict: bool, todo: bool) -> int:
    errors: list[str] = []
    warnings: list[str] = []
    shards = load_shards(errors)

    # cross-shard duplicates
    seen: dict[str, tuple[str, str]] = {}
    for shard, data in shards.items():
        for k, v in data.items():
            if k in seen:
                other, ov = seen[k]
                if ov != v:
                    errors.append(f"duplicate key with different values: {k!r} in {other} and {shard}")
                else:
                    warnings.append(f"duplicate key (same value): {k!r} in {other} and {shard}")
            else:
                seen[k] = (shard, v)

    # placeholder parity / untranslated / glossary
    untranslated: dict[str, list[str]] = defaultdict(list)
    missing_placeholder: list[str] = []
    bad_terms: list[str] = []
    for shard, data in shards.items():
        if shard == common.INFO_PLIST_SHARD:
            for k, v in data.items():
                if v.strip() == k:
                    untranslated[shard].append(k)
            continue
        for k, v in data.items():
            if placeholder_classes(k) != placeholder_classes(v):
                missing_placeholder.append(f"{shard}: {k!r} -> {v!r} (placeholders differ)")
            if k.count("%%") != v.count("%%"):
                missing_placeholder.append(f"{shard}: {k!r} -> {v!r} (literal %% count differs)")
            if v.strip() == k and k not in common.ALLOW_SAME:
                untranslated[shard].append(k)
            if k in REQUIRED_TERMS and v.strip() != REQUIRED_TERMS[k]:
                bad_terms.append(f"{shard}: {k!r} should be {REQUIRED_TERMS[k]!r}, got {v!r}")
    errors.extend(missing_placeholder)
    warnings.extend(bad_terms)

    # coverage against inventory
    inv_data = common.load_json(common.INVENTORY_JSON, {"entries": []})
    inv_entries = inv_data.get("entries", [])
    inv_keys = {e["key"] for e in inv_entries if e["kind"] in ("literal", "dynamic", "plist")}
    dict_keys = set(seen.keys())
    missing = sorted(inv_keys - dict_keys)
    extra = sorted(dict_keys - inv_keys)

    # dynamic rules
    rules_errors: list[str] = []
    rules_path = common.DICTS_DIR / common.RULES_FILE
    rules_data = common.load_json(rules_path, {"rules": []})
    rules = rules_data.get("rules", []) if isinstance(rules_data, dict) else []
    if not isinstance(rules, list):
        rules_errors.append("dynamic-rules.json: 'rules' must be a list")
        rules = []
    rule_ids = set()
    for i, rule in enumerate(rules):
        if not isinstance(rule, dict) or not isinstance(rule.get("pattern"), str) or not isinstance(rule.get("replacement"), str):
            rules_errors.append(f"dynamic-rules.json: rule #{i} needs string pattern/replacement")
            continue
        rid = rule.get("id") or f"#{i}"
        if rid in rule_ids:
            rules_errors.append(f"dynamic-rules.json: duplicate rule id {rid!r}")
        rule_ids.add(rid)
        try:
            rx = re.compile(rule["pattern"])
        except re.error as e:
            rules_errors.append(f"dynamic-rules.json: rule {rid!r} invalid regex: {e}")
            continue
        groups = rx.groups
        for ref in re.findall(r"\$(\d+)", rule["replacement"]):
            if int(ref) > groups:
                rules_errors.append(f"dynamic-rules.json: rule {rid!r} uses ${ref} but pattern has {groups} groups")
    errors.extend(rules_errors)

    total = sum(len(v) for v in shards.values())
    untr_total = sum(len(v) for v in untranslated.values())
    print("== Freefall zh-Hans audit ==")
    print(f"dictionary keys: {total} (inventory: {len(inv_keys)})")
    print(f"untranslated:    {untr_total}")
    print(f"missing from dict: {len(missing)}; extra in dict: {len(extra)}")
    print(f"placeholder errors: {len(missing_placeholder)}; glossary warnings: {len(bad_terms)}")
    print(f"dynamic rules: {len(rules)}; rule errors: {len(rules_errors)}")
    if missing:
        print("missing keys (first 20):")
        for k in missing[:20]:
            print("  -", k)
    if extra:
        print("extra keys (first 20):")
        for k in extra[:20]:
            print("  +", k)

    if todo:
        print("\n== untranslated by shard ==")
        for shard in common.SHARDS + [common.INFO_PLIST_SHARD]:
            items = untranslated.get(shard, [])
            if not items:
                continue
            print(f"\n[{shard}] {len(items)}")
            for k in items:
                print("  -", k.replace("\n", "\\n"))

    if errors:
        print(f"\nERRORS ({len(errors)}):")
        for e in errors[:80]:
            print("  -", e)
    if warnings:
        print(f"\nWARNINGS ({len(warnings)}):")
        for w in warnings[:40]:
            print("  -", w)

    report = {
        "dictionary_keys": total,
        "untranslated": untr_total,
        "untranslated_by_shard": {k: len(v) for k, v in untranslated.items()},
        "missing": missing,
        "extra": extra,
        "errors": errors,
        "warnings": warnings,
        "rules": len(rules),
    }
    common.save_json(common.INVENTORY_DIR / "audit-report.json", report)

    if errors:
        return 1
    if strict and (untr_total > 0 or missing):
        print(f"\nstrict: still {untr_total} untranslated and {len(missing)} missing keys")
        return 1
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--strict", action="store_true", help="fail if anything is untranslated or missing")
    ap.add_argument("--anchors", action="store_true", help="also dry-run source patches + textwrap")
    ap.add_argument("--todo", action="store_true", help="list untranslated keys by shard")
    ap.add_argument("--repo")
    args = ap.parse_args()
    if args.repo:
        common.REPO = Path(args.repo).resolve()
    code = audit(args.strict, args.todo)
    if args.anchors:
        import inject
        r = inject.dry_run()
        print(f"\n== anchor dry-run: {len(r['patches'])} anchors, {len(r['textwrap'])} files / "
              f"{sum(r['textwrap'].values())} textwrap expressions ==")
        if r["errors"]:
            for e in r["errors"]:
                print("  -", e)
            code = 1
    return code


if __name__ == "__main__":
    raise SystemExit(main())
