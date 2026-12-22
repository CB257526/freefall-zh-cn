#!/usr/bin/env python3
"""Shared paths, constants and helpers for the Freefall enhancement project."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_REPO = ROOT.parent / "freefall"
REPO = Path(os.environ.get("FREEFALL_REPO", str(DEFAULT_REPO))).resolve()

PROJECT_NAME = "freefall-enhance"
PROJECT_VERSION = "0.1.0"
SUPPORTED_UPSTREAM_VERSION = "0.3.0"
BUNDLE_ID = "ai.freefall.app"
LANGUAGE = "zh-Hans"

ZH_DIR = ROOT / "zh-cn"
DICTS_DIR = ZH_DIR / "dicts" / LANGUAGE
INVENTORY_DIR = ZH_DIR / "inventory"
STAGING_DIR = ROOT / ".staging"
BUILD_DIR = ROOT / "build"
PAYLOAD_DIR = ROOT / "payload"

INVENTORY_JSON = INVENTORY_DIR / "inventory.json"
INVENTORY_MD = INVENTORY_DIR / "inventory.md"
TEMPLATES_JSON = INVENTORY_DIR / "templates.json"
TEMPLATES_MD = INVENTORY_DIR / "templates.md"
GLOSSARY_MD = ZH_DIR / "glossary.md"
STYLE_GUIDE_MD = ZH_DIR / "style-guide.md"

# 21 content shards + info-plist.json + dynamic-rules.json
SHARDS = [
    "settings-general.json",
    "settings-voice.json",
    "settings-models.json",
    "settings-safety-privacy.json",
    "settings-shortcuts-about.json",
    "popover-static.json",
    "popover-dynamic.json",
    "onboarding-agent.json",
    "onboarding-share-permissions.json",
    "onboarding-voice.json",
    "onboarding-practice.json",
    "history.json",
    "overlay-pills.json",
    "overlay-draw.json",
    "client-runtime.json",
    "core-companion-notice.json",
    "core-disclosure.json",
    "core-settings-notices.json",
    "appkit-menus-alerts.json",
    "brain-messages-errors.json",
    "brain-messages-misc.json",
]
INFO_PLIST_SHARD = "info-plist.json"
RULES_FILE = "dynamic-rules.json"
ALL_JSON_FILES = SHARDS + [INFO_PLIST_SHARD, RULES_FILE]

SHARD_DESCRIPTIONS = {
    "settings-general.json": "Settings > General, Startup",
    "settings-voice.json": "Settings > Voice, Speech recognition, Spoken replies",
    "settings-models.json": "Settings > Models, Brain section, API keys, ChatGPT plan",
    "settings-safety-privacy.json": "Settings > Safety, Privacy, Memory, App notes, Permissions",
    "settings-shortcuts-about.json": "Settings > Shortcuts, About",
    "popover-static.json": "Popover static labels, buttons, modes, footer, shared components",
    "popover-dynamic.json": "Popover dynamic status/notices + AppState messages",
    "onboarding-agent.json": "Onboarding header/footer/copy + Agent step",
    "onboarding-share-permissions.json": "Onboarding Share/Disclosure + Permissions + disclosure window",
    "onboarding-voice.json": "Onboarding Voice step + speech model list",
    "onboarding-practice.json": "Onboarding Practice step, onboarding helper components/art",
    "history.json": "History window",
    "overlay-pills.json": "Overlay label pill, confirm pill, speech bubble, buddy state words",
    "overlay-draw.json": "Overlay drawing layer, demo stage, overlay root",
    "client-runtime.json": "Client runtime notes: login item, brain process, sessions, executor, live support",
    "core-companion-notice.json": "CompanionNotice short/full error and status notices",
    "core-disclosure.json": "Disclosure first-run text, indicator, menu bar title, memory/app notes lines",
    "core-settings-notices.json": "InputReadiness, ModelChoice, Safety, Shortcuts, KeyCheck, ChatGPTPlan, SpeechInstall, BrainLaunch, Onboarding, AgentAccounts, UpdateCheck/Install, Companion",
    "appkit-menus-alerts.json": "Native menus, status bar tooltips, window titles, update alerts",
    "brain-messages-errors.json": "Python brain error/notice messages (session, speech, providers)",
    "brain-messages-misc.json": "Python brain other user-visible notices (update etc.)",
}

# Single words / acronyms that legitimately stay the same in Chinese.
ALLOW_SAME = {
    "Freefall", "OpenAI", "Anthropic", "Gemini", "OpenRouter", "DeepSeek", "Ollama", "ChatGPT",
    "Codex", "Claude", "Antigravity", "Whisper", "Parakeet", "Canary", "API", "URL", "MCP",
    "JSON", "HTTP", "HTTPS", "AI", "ID", "macOS", "iOS", "Windows", "Linux", "Esc", "Return",
    "Space", "Tab", "Shift", "Control", "Command", "Option", "Fn", "OK", "Live", "Mode",
    "Model", "History", "Settings", "On", "Off", "See", "Send", "Think", "Act", "App", "Check",
    # Company / provider / model names and technical strings that stay as-is.
    "Alibaba Cloud", "Amazon", "Cohere", "Google", "Groq", "LM Studio", "Meta", "Microsoft",
    "Mistral", "Moonshot AI", "Nemotron", "Vercel", "Zhipu AI",
    "Canary 180M Flash", "Parakeet v3", "Whisper Small", "Whisper Turbo",
    # Key names / shortcuts / technical fragments.
    "Esc Esc", "⌃ control", "Delete", "End", "Fwd Delete", "Home", "Page Down", "Page Up",
    "cmd+,", "cmd+`", "Errno 48",
    "Library/Application Support/Freefall/readiness.json",
    "anchor apple generic and certificate leaf[field.1.2.840.113635.100.6.1.13]",
    "freefall owner app", "freefall owner brain",
    'while kill -0 "$1" 2>/dev/null; do sleep 0.2; done; /usr/bin/open "$2"',
}

PLACEHOLDER_RE = re.compile(r"%(?:@|lld|ld|d|lf|\.\d+f|\.\d+lf|s|@)")


def ensure_dirs() -> None:
    for d in (DICTS_DIR, INVENTORY_DIR, PAYLOAD_DIR):
        d.mkdir(parents=True, exist_ok=True)


def load_json(path: Path, default):
    if not path.exists():
        return default
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")


def rel_to_repo(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(REPO))
    except ValueError:
        return str(path)


def shard_for_path(relpath: str, line: int = 0, kind: str = "dynamic") -> str:
    """Map a source file (and line) to a dictionary shard."""
    p = relpath.replace("\\", "/")
    name = Path(p).name

    if p.startswith("src/freefall/"):
        if name in ("session.py", "__init__.py", "base.py", "stt.py"):
            return "brain-messages-errors.json"
        return "brain-messages-misc.json"

    if p.startswith("app/Sources/FreefallApp/"):
        if name == "SettingsView.swift":
            return "settings-general.json"  # refined by extractor ranges
        if name == "SpeechModel.swift":
            return "settings-voice.json"
        if name == "ChatGPTPlanOption.swift":
            return "settings-models.json"
        if name == "ShortcutRecorder.swift":
            return "settings-shortcuts-about.json"
        if name == "PopoverView.swift":
            return "popover-static.json" if kind == "literal" else "popover-dynamic.json"
        if name in ("AppState.swift", "AppState+FirstModel.swift", "AppState+Report.swift", "AppNotesModel.swift"):
            return "popover-dynamic.json"
        if name == "HistoryView.swift":
            return "history.json"
        if name == "ShareView.swift":
            return "onboarding-share-permissions.json"
        if name == "OnboardingAgentStep.swift":
            return "onboarding-agent.json"
        if name == "OnboardingVoiceStep.swift":
            return "onboarding-voice.json"
        if name in ("OnboardingView.swift", "OnboardingStyle.swift", "OnboardingArt.swift"):
            return "onboarding-practice.json"  # OnboardingView refined by extractor ranges
        if name == "main.swift":
            return "appkit-menus-alerts.json"
        if name == "UpdateController.swift":
            return "appkit-menus-alerts.json"
        if name == "Components.swift":
            return "popover-static.json"
        return "popover-static.json"

    if p.startswith("app/Sources/FreefallClient/"):
        if name in ("BuddyViews.swift", "BuddyModel.swift", "Theme.swift"):
            return "overlay-pills.json"
        if name in ("Overlay.swift", "DrawLayer.swift", "DrawOverlay.swift", "DemoStage.swift"):
            return "overlay-draw.json"
        return "client-runtime.json"

    if p.startswith("app/Sources/FreefallCore/"):
        if name == "CompanionNotice.swift":
            return "core-companion-notice.json"
        if name == "Disclosure.swift":
            return "core-disclosure.json"
        return "core-settings-notices.json"

    return "popover-dynamic.json"


def looks_like_ui_text(s: str) -> bool:
    """Heuristic filter for candidate English UI strings (keeps phrases, drops identifiers)."""
    if not s:
        return False
    s = s.strip()
    if len(s) < 1 or len(s) > 700:
        return False
    if "\n" in s or "\r" in s or "\t" in s:
        return False
    if not re.search(r"[A-Za-z]", s):
        return False
    if s.startswith(("/", "~", ".", "#", "http://", "https://", "ws://", "wss://", "file://", "data:", "$", "?", ")", "]", "}", "[", "{", "|", "\\", ";", ",", ":", "=", "+", "*", "<", ">")):
        return False
    if "://" in s or "[redacted]" in s or "[^" in s:
        return False
    if s.startswith(("CFBundle", "NSUser", "NSApp", "NSWindow", "NSMenuItem", "FREEFALL_")):
        return False
    if re.fullmatch(r"[A-Z][A-Z0-9_]+", s):
        return False
    if re.fullmatch(r"%[-0-9.@a-zA-Z]+", s):
        return False
    if re.search(r"\\\(|%[@a-z]", s):
        return False
    if re.fullmatch(r"\d+(\.\d+)?\s*(MB|GB|KB|kB|ms|s|h)", s):
        return False
    # Technical identifiers without spaces
    if " " not in s:
        if "." in s or ":" in s or "/" in s or "_" in s:
            return False
        if re.fullmatch(r"[a-z][A-Za-z0-9]*", s):
            return False
        if re.search(r"[a-z][A-Z]", s):  # camelCase like CFBundleIdentifier
            return False
        if re.match(r"^[A-Z]{2,}[a-z]", s):  # CFBundle...
            return False
        if re.fullmatch(r"[A-Za-z0-9+-]+", s) and s not in ALLOW_SAME and not s[0].isupper():
            return False
        if re.fullmatch(r"[A-Z0-9]{1,3}", s) and s not in ALLOW_SAME:
            return False
        if re.search(r"\d", s):
            return False
        if len(s) < 2:
            return False
    return True


def norm_ws(s: str) -> str:
    return " ".join(s.split())
