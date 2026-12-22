#!/usr/bin/env python3
"""Stage the Freefall app, inject the L10n engine + patches + resources.

    python3 scripts/inject.py --dry-run     # validate anchors/textwrap only (no files written)
    python3 scripts/inject.py               # build .staging/app + .staging/resources
"""

from __future__ import annotations

import argparse
import json
import plistlib
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common
import patches
import textwrap

SKIP_APP_FILES = {"Shots.swift", "SelfTest.swift", "StaleThresholdView.swift"}
UI_WRAP_GLOBS = ["Sources/FreefallApp/*.swift", "Sources/FreefallClient/UI/*.swift"]


def _ui_files(app_dir: Path) -> list[Path]:
    out: list[Path] = []
    for g in UI_WRAP_GLOBS:
        for p in sorted(app_dir.glob(g)):
            if p.name in SKIP_APP_FILES:
                continue
            out.append(p)
    return out


def _patch_bundle_sh(text: str) -> tuple[str, list[str]]:
    checks: list[str] = []
    old_cd = 'set -eu\ncd "$(dirname "$0")/.."\n\nCONFIG="${FREEFALL_CONFIG:-release}"'
    new_cd = ('set -eu\ncd "$(dirname "$0")/.."\nLOCALIZATION_RESOURCES="${FREEFALL_L10N_RESOURCES:-}"\n\n'
              'CONFIG="${FREEFALL_CONFIG:-release}"')
    if text.count(old_cd) != 1:
        raise ValueError("bundle.sh anchor (cd/config) not found exactly once")
    text = text.replace(old_cd, new_cd, 1)
    checks.append("bundle.sh:localization-env")
    old_block = (
        '  if [ "$name" = Freefall ]; then\n'
        "    # The benchmark's model picks (best overall, best value, best local per\n"
        "    # provider), read by the app for its defaults and the Models page.\n"
        '    cp ../src/freefall/model_picks.json "$app/Contents/Resources/model_picks.json"\n'
        "  fi"
    )
    new_block = (
        '  if [ "$name" = Freefall ]; then\n'
        "    # The benchmark's model picks (best overall, best value, best local per\n"
        "    # provider), read by the app for its defaults and the Models page.\n"
        '    cp ../src/freefall/model_picks.json "$app/Contents/Resources/model_picks.json"\n'
        '    if [ -n "${LOCALIZATION_RESOURCES:-}" ] && [ -d "$LOCALIZATION_RESOURCES" ]; then\n'
        '      cp -R "$LOCALIZATION_RESOURCES/zh-Hans.lproj" "$app/Contents/Resources/"\n'
        '      mkdir -p "$app/Contents/Resources/i18n"\n'
        '      cp -R "$LOCALIZATION_RESOURCES/i18n/zh-Hans" "$app/Contents/Resources/i18n/"\n'
        "    fi\n"
        "  fi"
    )
    if text.count(old_block) != 1:
        raise ValueError("bundle.sh anchor (make_app Freefall resources) not found exactly once")
    text = text.replace(old_block, new_block, 1)
    checks.append("bundle.sh:copy-localization-resources")
    return text, checks


def _patch_plist(data: dict) -> dict:
    data["CFBundleDevelopmentRegion"] = "zh-Hans"
    data["CFBundleLocalizations"] = ["zh-Hans"]
    return data


def dry_run() -> dict:
    app_dir = common.REPO / "app"
    report = {"patches": [], "textwrap": {}, "errors": []}
    patched_texts: dict[str, str] = {}
    for rel in patches.files_patched():
        p = app_dir / rel
        if not p.exists():
            report["errors"].append(f"missing patch target: {rel}")
            continue
        try:
            new_text, matched = patches.apply_to_text(rel, p.read_text(encoding="utf-8"))
            patched_texts[rel] = new_text
            report["patches"].extend(matched)
        except ValueError as e:
            report["errors"].append(str(e))
    for p in _ui_files(app_dir):
        rel = p.relative_to(app_dir).as_posix()
        text = patched_texts.get(rel, p.read_text(encoding="utf-8"))
        try:
            _, n = textwrap.wrap_swift(text, rel)
            if n:
                report["textwrap"][rel] = n
        except Exception as e:  # noqa: BLE001
            report["errors"].append(f"textwrap {rel}: {e}")
    bsh = app_dir / "scripts/bundle.sh"
    if bsh.exists():
        try:
            _, checks = _patch_bundle_sh(bsh.read_text(encoding="utf-8"))
            report["patches"].extend(checks)
        except ValueError as e:
            report["errors"].append(str(e))
    return report


def stage() -> dict:
    repo = common.REPO
    app_src = repo / "app"
    if not (app_src / "Sources").exists():
        raise SystemExit(f"error: not a Freefall repo: {repo}")
    staging = common.STAGING_DIR
    staging.mkdir(parents=True, exist_ok=True)
    app_dir = staging / "app"

    def ignore(_dir: str, names: list[str]) -> set[str]:
        return {n for n in names if n in ("build", ".build", ".DS_Store")}

    # Reuse .staging/app so SwiftPM's .build cache survives re-injection.
    # Every source/resource file is overwritten from the pristine repo copy;
    # stale files are harmless and a clean rebuild can remove .staging manually.
    shutil.copytree(app_src, app_dir, ignore=ignore, dirs_exist_ok=True)
    # bundle.sh reads ../src/freefall/model_picks.json
    src_link = staging / "src"
    wanted_src = (repo / "src").resolve()
    if src_link.is_symlink() and src_link.resolve() != wanted_src:
        src_link.unlink()
    if not src_link.exists():
        src_link.symlink_to(repo / "src", target_is_directory=True)

    # 1. engine
    l10n_dir = app_dir / "Sources/FreefallCore/L10n"
    l10n_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(common.ROOT / "engine/L10n.swift", l10n_dir / "L10n.swift")
    shutil.copy2(common.ROOT / "engine/StaleThreshold.swift", l10n_dir / "StaleThreshold.swift")
    shutil.copy2(common.ROOT / "engine/StaleThresholdView.swift", app_dir / "Sources/FreefallApp/StaleThresholdView.swift")

    # 2. hand patches
    patched_ids: list[str] = []
    for rel in patches.files_patched():
        p = app_dir / rel
        if not p.exists():
            raise SystemExit(f"error: missing patch target: {rel}")
        text, matched = patches.apply_to_text(rel, p.read_text(encoding="utf-8"))
        p.write_text(text, encoding="utf-8")
        patched_ids.extend(matched)

    # 3. dynamic SwiftUI text wrapping
    wrapped: dict[str, int] = {}
    for p in _ui_files(app_dir):
        rel = p.relative_to(app_dir).as_posix()
        text = p.read_text(encoding="utf-8")
        new, n = textwrap.wrap_swift(text, rel)
        if n:
            p.write_text(new, encoding="utf-8")
            wrapped[rel] = n

    # 4. bundle.sh
    bsh = app_dir / "scripts/bundle.sh"
    btext, checks = _patch_bundle_sh(bsh.read_text(encoding="utf-8"))
    bsh.write_text(btext, encoding="utf-8")
    patched_ids.extend(checks)

    # 5. Info.plist
    plist_path = app_dir / "Resources/Freefall-Info.plist"
    with plist_path.open("rb") as f:
        plist = plistlib.load(f)
    plist = _patch_plist(plist)
    with plist_path.open("wb") as f:
        plistlib.dump(plist, f, sort_keys=True)

    # 6. resources
    resources = staging / "resources"
    subprocess.run([sys.executable, str(common.ROOT / "scripts/build_strings.py"), "--out", str(resources)], check=True)

    report = {
        "repo": str(repo),
        "staging": str(staging),
        "patches": patched_ids,
        "textwrap": wrapped,
        "textwrap_total": sum(wrapped.values()),
        "resources": str(resources),
    }
    (staging / "injection-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                                    encoding="utf-8")
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    if args.repo:
        common.REPO = Path(args.repo).resolve()
    if not (common.REPO / "app/Sources").exists():
        print(f"error: Freefall repo not found at {common.REPO}", file=sys.stderr)
        return 2
    if args.dry_run:
        r = dry_run()
        print(f"dry-run: {len(r['patches'])} patch anchors, textwrap files={len(r['textwrap'])} "
              f"({sum(r['textwrap'].values())} expressions)")
        if r["errors"]:
            print("errors:", file=sys.stderr)
            for e in r["errors"]:
                print(" -", e, file=sys.stderr)
            return 1
        return 0
    r = stage()
    print(f"staged: {r['staging']}")
    print(f"patches: {len(r['patches'])}; textwrap: {r['textwrap_total']} expressions in {len(r['textwrap'])} files")
    print(f"resources: {r['resources']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
