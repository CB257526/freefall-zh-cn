#!/usr/bin/env python3
"""Build app resources from the zh-Hans dictionary shards.

Outputs (under --out, default build/resources):
    zh-Hans.lproj/Localizable.strings
    zh-Hans.lproj/InfoPlist.strings
    i18n/zh-Hans/*.json          (runtime dictionary + dynamic-rules.json)
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common


def strings_escape(s: str) -> str:
    return (s.replace("\\", "\\\\").replace('"', '\\"')
            .replace("\n", "\\n").replace("\r", "\\r").replace("\t", "\\t"))


ARG_RE = re.compile(r"%(?:@|lld|ld|d)")


def _replace_arg_placeholders(s: str, specs: list[str]) -> str:
    out: list[str] = []
    idx = 0
    last = 0
    for m in ARG_RE.finditer(s):
        out.append(s[last:m.start()])
        out.append(specs[idx] if idx < len(specs) else m.group(0))
        idx += 1
        last = m.end()
    out.append(s[last:])
    return "".join(out)


def placeholder_variants(key: str, value: str) -> list[tuple[str, str]]:
    """SwiftUI LocalizedStringKey turns Int interpolations into %lld, String into %@.

    The extractor cannot always know the interpolated type, so emit every
    %@ -> %lld substitution (at most 3 placeholders -> 8 variants).
    """
    n = len(ARG_RE.findall(key))
    if n == 0 or n > 3 or len(ARG_RE.findall(value)) != n:
        return [(key, value)]
    out: list[tuple[str, str]] = []
    seen = set()
    for mask in range(1 << n):
        specs = ["%lld" if (mask >> i) & 1 else "%@" for i in range(n)]
        k = _replace_arg_placeholders(key, specs)
        v = _replace_arg_placeholders(value, specs)
        if k not in seen:
            seen.add(k)
            out.append((k, v))
    return out


def load_all_dicts() -> tuple[dict[str, str], dict[str, str]]:
    merged: dict[str, str] = {}
    sources: dict[str, str] = {}
    for shard in common.SHARDS:
        data = common.load_json(common.DICTS_DIR / shard, {})
        if not isinstance(data, dict):
            raise SystemExit(f"error: {shard} is not a JSON object")
        for k, v in data.items():
            if not isinstance(k, str) or not isinstance(v, str):
                continue
            if k in merged and merged[k] != v:
                raise SystemExit(f"error: duplicate key with different value in {shard}: {k!r}")
            merged[k] = v
            sources[k] = shard
    return merged, sources


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=str(common.BUILD_DIR / "resources"))
    args = ap.parse_args()
    out = Path(args.out)
    lproj = out / "zh-Hans.lproj"
    i18n = out / "i18n" / common.LANGUAGE
    if out.exists():
        shutil.rmtree(out)
    lproj.mkdir(parents=True)
    i18n.mkdir(parents=True)

    table, _ = load_all_dicts()
    lines: list[str] = []
    emitted = 0
    for key in sorted(table):
        val = table[key]
        if not val:
            continue
        for k, v in placeholder_variants(key, val):
            lines.append(f'"{strings_escape(k)}" = "{strings_escape(v)}";')
            emitted += 1
    (lproj / "Localizable.strings").write_text("\n".join(lines) + "\n", encoding="utf-8")

    plist = common.load_json(common.DICTS_DIR / common.INFO_PLIST_SHARD, {})
    plines = [f'"{strings_escape(k)}" = "{strings_escape(v)}";' for k, v in sorted(plist.items()) if isinstance(v, str)]
    (lproj / "InfoPlist.strings").write_text("\n".join(plines) + "\n", encoding="utf-8")

    for src in sorted(common.DICTS_DIR.glob("*.json")):
        if src.name == common.INFO_PLIST_SHARD:
            continue
        shutil.copy2(src, i18n / src.name)

    manifest = {
        "language": common.LANGUAGE,
        "keys": len(table),
        "strings_entries": emitted,
        "plist_entries": len(plist),
        "out": str(out),
    }
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"built {out}: {len(table)} keys -> {emitted} Localizable.strings entries, {len(plist)} InfoPlist entries")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
