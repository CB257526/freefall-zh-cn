#!/usr/bin/env python3
"""Wrap dynamic SwiftUI text arguments with L10n.t(...) in a Swift source text.

This is the Swift analogue of the Antigravity project's runtime DOM text walker:
literal SwiftUI strings are localized by Localizable.strings, while dynamic
String expressions passed to Text/Label/Button/LabeledContent/.help/... are
wrapped so the runtime dictionary + template rules can translate them.
"""

from __future__ import annotations

import re

import swift_text as st
CALL_NAMES = ["Text", "Label", "Button", "LabeledContent"]
DOT_CALL_NAMES = ["help", "accessibilityLabel", "accessibilityHint", "accessibilityValue"]

# Expressions that must never be translated (user/model data, identifiers, technical text).
GLOBAL_SKIP = {
    "$0", "$1", "t.title", "s.line", "s.text",
    't.notes.joined(separator: " ")',
    "s.started.formatted(date: .omitted, time: .shortened)",
    "DiagnosticReport.contents", "page.absoluteString",
    "state.model", "state.provider", "state.privateApp", "state.sharedApp",
    "chosen.name", "m.name", "v.name", "cli.accountName", "e.text", "app",
}

FILE_SKIP = {
    "PopoverView.swift": {"text"},
    "SettingsView.swift": {"line"},
    "DrawLayer.swift": {"text", "s", "t"},
    "DrawOverlay.swift": {"text", "s", "t"},
    "BuddyViews.swift": {"shown"},
    "Overlay.swift": {"text", 'ink.text ?? ""'},
}

# In these files the helper methods already translate their arguments (see patches.py).
SKIP_DOT_CALLS_IN_FILE = {
    "OnboardingStyle.swift": {"accessibilityLabel", "accessibilityHint", "accessibilityValue"},
}

SKIP_PREFIXES = (
    "Image(", "AttributedString(", "URL(", "LocalizedStringKey(", "L10n.", "L10n(",
    "Self.attributed(", "{", "verbatim:", "date:", "timerInterval:", "style:",
)


def _should_wrap(expr: str, relpath: str, call_name: str) -> bool:
    e = " ".join(expr.split()).strip()
    if not e:
        return False
    if e in GLOBAL_SKIP:
        return False
    if e in FILE_SKIP.get(relpath, set()):
        return False
    if e.startswith(SKIP_PREFIXES):
        return False
    if st.single_literal_arg(e):
        return False
    # Labeled argument like `action: ...`, `verbatim: ...` (a ternary's `? :` is not a label)
    if re.match(r"^[A-Za-z_][A-Za-z0-9_]*\s*:", e):
        return False
    # `Text(date, style:)` and other multi-arg Text initializers are not string text
    parts, _, _ = st.split_top_level(e)
    if call_name == "Text" and len(parts) > 1:
        return False
    if e.startswith("."):
        return False
    return True


def wrap_swift(text: str, relpath: str) -> tuple[str, int]:
    """Return (new_text, wrapped_count)."""
    name = relpath.rsplit("/", 1)[-1]
    calls = st.iter_calls(text, CALL_NAMES) + st.iter_dot_calls(text, DOT_CALL_NAMES)
    # Process from the end so earlier offsets stay valid. Recompute the matching
    # paren for each call because inner replacements may have changed its length.
    calls.sort(key=lambda c: c["open"], reverse=True)
    wrapped = 0
    for call in calls:
        cname = call["name"]
        is_dot = cname in DOT_CALL_NAMES
        if is_dot and cname in SKIP_DOT_CALLS_IN_FILE.get(name, set()):
            continue
        open_idx = call["open"]
        if open_idx >= len(text) or text[open_idx] != "(":
            continue
        close_idx = st.find_matching_paren(text, open_idx)
        if close_idx < 0:
            continue
        arg = text[open_idx + 1:close_idx]
        parts, _, _ = st.split_top_level(arg)
        if not parts:
            continue
        first = parts[0]
        if not _should_wrap(first, name, cname):
            continue
        # For dot calls the whole argument is one expression; for named calls only
        # the first positional argument is wrapped.
        start = open_idx + 1
        end = start + len(first)
        text = text[:start] + "L10n.t(" + text[start:end].strip() + ")" + text[end:]
        wrapped += 1
    if wrapped:
        text = _ensure_import(text)
    return text, wrapped


def _ensure_import(text: str) -> str:
    if re.search(r"^\s*import\s+FreefallCore\s*$", text, re.M):
        return text
    lines = text.splitlines(keepends=True)
    last_import = -1
    for i, line in enumerate(lines):
        if re.match(r"^\s*import\s+\w+", line):
            last_import = i
    if last_import >= 0:
        lines.insert(last_import + 1, "import FreefallCore\n")
    else:
        lines.insert(0, "import FreefallCore\n")
    return "".join(lines)
