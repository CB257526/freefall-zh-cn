#!/usr/bin/env python3
"""Small Swift-aware text helpers: comments/strings scanning, call argument extraction."""

from __future__ import annotations

import re
from typing import Iterator


def _skip_block_comment(text: str, i: int) -> int:
    n = len(text)
    depth = 1
    j = i + 2
    while j < n and depth > 0:
        if text.startswith("/*", j):
            depth += 1
            j += 2
        elif text.startswith("*/", j):
            depth -= 1
            j += 2
        else:
            j += 1
    return j


def _skip_string(text: str, i: int) -> int:
    """i points at the opening quote (single or triple). Returns index after the closing quote."""
    n = len(text)
    if text.startswith('"""', i):
        j = i + 3
        while j < n:
            if text.startswith('"""', j):
                return j + 3
            if text[j] == "\\":
                j += 2
                continue
            j += 1
        return n
    j = i + 1
    while j < n:
        ch = text[j]
        if ch == "\\":
            # interpolation \( ... ) may contain nested strings; skip to matching )
            if j + 1 < n and text[j + 1] == "(":
                j += 2
                depth = 1
                while j < n and depth > 0:
                    c = text[j]
                    if c == '"':
                        j = _skip_string(text, j)
                        continue
                    if c == "(":
                        depth += 1
                    elif c == ")":
                        depth -= 1
                    j += 1
                continue
            j += 2
            continue
        if ch == '"':
            return j + 1
        j += 1
    return n


def code_segments(text: str) -> Iterator[tuple[int, int]]:
    """Yield (start, end) ranges of text that are code (not comments, not inside string literals)."""
    n = len(text)
    i = 0
    seg_start = 0
    while i < n:
        if text.startswith("//", i):
            if seg_start < i:
                yield seg_start, i
            j = text.find("\n", i)
            i = n if j < 0 else j
            seg_start = i
            continue
        if text.startswith("/*", i):
            if seg_start < i:
                yield seg_start, i
            i = _skip_block_comment(text, i)
            seg_start = i
            continue
        if text[i] == '"':
            if seg_start < i:
                yield seg_start, i
            i = _skip_string(text, i)
            seg_start = i
            continue
        i += 1
    if seg_start < n:
        yield seg_start, n


def scan_literals(text: str) -> list[dict]:
    """Return every Swift string literal with its raw content and position."""
    out: list[dict] = []
    n = len(text)
    i = 0
    while i < n:
        if text.startswith("//", i):
            j = text.find("\n", i)
            i = n if j < 0 else j
            continue
        if text.startswith("/*", i):
            i = _skip_block_comment(text, i)
            continue
        if text[i] == '"':
            start = i
            line = text.count("\n", 0, start) + 1
            if text.startswith('"""', i):
                end = _skip_string(text, i)
                raw = text[i + 3:end - 3] if end - 3 >= i + 3 else text[i + 3:end]
                out.append({"raw": raw, "line": line, "start": start, "end": end, "multiline": True})
                i = end
                continue
            end = _skip_string(text, i)
            raw = text[i + 1:end - 1] if end - 1 >= i + 1 else text[i + 1:end]
            out.append({"raw": raw, "line": line, "start": start, "end": end, "multiline": False})
            i = end
            continue
        i += 1
    return out


def _find_interp_end(raw: str, start: int) -> int:
    """start points at '\\('; return index just after the matching ')'."""
    n = len(raw)
    j = start + 2
    depth = 1
    while j < n and depth > 0:
        c = raw[j]
        if c == '"':
            j = _skip_string(raw, j)
            continue
        if c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
        j += 1
    return j


def split_template(raw: str) -> list[tuple[str, str]]:
    """Split raw literal content into ('text', decoded) and ('expr', expr_source) parts."""
    parts: list[tuple[str, str]] = []
    buf: list[str] = []
    i = 0
    n = len(raw)

    def flush_text() -> None:
        if buf:
            parts.append(("text", decode_escapes("".join(buf))))
            buf.clear()

    while i < n:
        if raw.startswith("\\(", i):
            flush_text()
            end = _find_interp_end(raw, i)
            expr = raw[i + 2:max(i + 2, end - 1)]
            parts.append(("expr", expr))
            i = end
            continue
        buf.append(raw[i])
        i += 1
    flush_text()
    return parts


def decode_escapes(s: str) -> str:
    """Decode common Swift string escapes (interpolations already split out)."""
    out: list[str] = []
    i = 0
    n = len(s)
    simple = {"n": "\n", "t": "\t", "r": "\r", '"': '"', "'": "'", "\\": "\\", "0": "\0"}
    while i < n:
        ch = s[i]
        if ch != "\\":
            out.append(ch)
            i += 1
            continue
        if i + 1 >= n:
            out.append(ch)
            break
        nxt = s[i + 1]
        if nxt == "u" and i + 2 < n and s[i + 2] == "{":
            end = s.find("}", i + 3)
            if end > 0:
                try:
                    out.append(chr(int(s[i + 3:end], 16)))
                except ValueError:
                    pass
                i = end + 1
                continue
        if nxt in simple:
            out.append(simple[nxt])
            i += 2
            continue
        # Unknown escape: keep the character itself (Swift treats \x as x for some cases)
        out.append(nxt)
        i += 2
    return "".join(out)


def literal_value(raw: str) -> str:
    """Decoded literal text with interpolations preserved as \\(...)."""
    parts = split_template(raw)
    out: list[str] = []
    for kind, val in parts:
        if kind == "text":
            out.append(val)
        else:
            out.append("\\(" + val + ")")
    return "".join(out)


def literal_key(raw: str) -> str:
    """SwiftUI LocalizedStringKey approximation: each interpolation becomes %@."""
    parts = split_template(raw)
    out: list[str] = []
    for kind, val in parts:
        out.append(val if kind == "text" else "%@")
    return "".join(out)


def has_interpolation(raw: str) -> bool:
    return "\\(" in raw


def template_regex(raw: str) -> tuple[str, str]:
    """Build a suggested anchored regex and replacement ($1..$n) for an interpolated literal."""
    parts = split_template(raw)
    regex: list[str] = ["^"]
    repl: list[str] = []
    n = 0
    for kind, val in parts:
        if kind == "text":
            regex.append(re.escape(val))
        else:
            n += 1
            regex.append("(.+?)")
            repl.append(f"${n}")
    regex.append("$")
    return "".join(regex), "".join(repl)


def find_matching_paren(text: str, open_idx: int) -> int:
    """open_idx points at '('; return index of matching ')' or -1."""
    n = len(text)
    j = open_idx + 1
    depth = 1
    while j < n:
        c = text[j]
        if text.startswith("//", j):
            k = text.find("\n", j)
            j = n if k < 0 else k
            continue
        if text.startswith("/*", j):
            j = _skip_block_comment(text, j)
            continue
        if c == '"':
            j = _skip_string(text, j)
            continue
        if c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return j
        j += 1
    return -1


def split_top_level(arg: str) -> tuple[list[str], bool, bool]:
    """Split a call argument list by top-level commas.

    Returns (parts, has_top_level_comma, has_top_level_colon_in_first_part).
    """
    parts: list[str] = []
    buf: list[str] = []
    depth = 0
    i = 0
    n = len(arg)
    in_str = False
    while i < n:
        c = arg[i]
        if in_str:
            buf.append(c)
            if c == "\\":
                if i + 1 < n:
                    buf.append(arg[i + 1])
                    i += 2
                    continue
            elif c == '"':
                in_str = False
            i += 1
            continue
        if c == '"':
            in_str = True
            buf.append(c)
            i += 1
            continue
        if c in "([{":
            depth += 1
        elif c in ")]}":
            depth = max(0, depth - 1)
        if c == "," and depth == 0:
            parts.append("".join(buf))
            buf = []
            i += 1
            continue
        buf.append(c)
        i += 1
    parts.append("".join(buf))
    first = parts[0] if parts else ""
    return parts, len(parts) > 1, _has_top_level_colon(first)


def _has_top_level_colon(s: str) -> bool:
    depth = 0
    i = 0
    n = len(s)
    in_str = False
    while i < n:
        c = s[i]
        if in_str:
            if c == "\\":
                i += 2
                continue
            if c == '"':
                in_str = False
            i += 1
            continue
        if c == '"':
            in_str = True
            i += 1
            continue
        if c in "([{":
            depth += 1
        elif c in ")]}":
            depth = max(0, depth - 1)
        elif c == ":" and depth == 0:
            return True
        i += 1
    return False


def iter_calls(text: str, names: list[str]) -> list[dict]:
    """Find calls `Name(` (outside strings/comments) with argument ranges.

    Each result: {name, match_start, open, close, arg}.
    """
    results: list[dict] = []
    pattern = re.compile(r"(?<![A-Za-z0-9_])(" + "|".join(re.escape(n) for n in names) + r")\(")
    for seg_start, seg_end in code_segments(text):
        seg = text[seg_start:seg_end]
        for m in pattern.finditer(seg):
            name = m.group(1)
            open_idx = seg_start + m.end() - 1
            close_idx = find_matching_paren(text, open_idx)
            if close_idx < 0:
                continue
            results.append({
                "name": name,
                "match_start": seg_start + m.start(),
                "open": open_idx,
                "close": close_idx,
                "arg": text[open_idx + 1:close_idx],
            })
    return results


def iter_dot_calls(text: str, names: list[str]) -> list[dict]:
    """Find `.name(` calls outside strings/comments."""
    results: list[dict] = []
    pattern = re.compile(r"\.(" + "|".join(re.escape(n) for n in names) + r")\(")
    for seg_start, seg_end in code_segments(text):
        seg = text[seg_start:seg_end]
        for m in pattern.finditer(seg):
            name = m.group(1)
            open_idx = seg_start + m.end() - 1
            close_idx = find_matching_paren(text, open_idx)
            if close_idx < 0:
                continue
            results.append({
                "name": name,
                "match_start": seg_start + m.start(),
                "open": open_idx,
                "close": close_idx,
                "arg": text[open_idx + 1:close_idx],
            })
    return results


def single_literal_arg(arg: str) -> tuple[str, str] | None:
    """If the argument (trimmed) is exactly one string literal, return (raw, quote_kind)."""
    s = arg.strip()
    if not s.startswith('"'):
        return None
    lits = scan_literals(s)
    if not lits:
        return None
    first = lits[0]
    if first["start"] != 0:
        return None
    if first["end"] != len(s):
        return None
    return first["raw"], ("triple" if first.get("multiline") else "single")


def line_at(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1
