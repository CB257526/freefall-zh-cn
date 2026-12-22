#!/usr/bin/env python3
"""Curated source anchors for the zh-Hans payload.

Everything here is applied to a STAGING COPY of Freefall's app/ directory by
inject.py; the original repository is never modified. Each replacement must
match exactly once (or an explicit count) or injection aborts loudly.
"""

from __future__ import annotations

from pathlib import Path

# file path is relative to the staging app/ directory
PATCHES: list[dict] = [
    {
        "id": "core-companion-notice",
        "file": "Sources/FreefallCore/CompanionNotice.swift",
        "replacements": [(
            "    public init(short: String, full: String) {\n"
            "        self.short = Self.fit(short)\n"
            "        self.full = full\n"
            "    }",
            "    public init(short: String, full: String) {\n"
            "        self.short = Self.fit(L10n.t(short))\n"
            "        self.full = L10n.t(full)\n"
            "    }",
        )],
    },
    {
        "id": "client-theme-import",
        "file": "Sources/FreefallClient/UI/Theme.swift",
        "replacements": [(
            "import AppKit\nimport SwiftUI\n",
            "import AppKit\nimport FreefallCore\nimport SwiftUI\n",
        )],
    },
    {
        "id": "client-buddy-state-words",
        "file": "Sources/FreefallClient/UI/Theme.swift",
        "replacements": [(
            "    public var word: String {\n"
            "        switch self {\n"
            "        case .idle: return \"\"\n"
            "        case .listening: return \"Listening\"\n"
            "        case .thinking: return \"Thinking\"\n"
            "        case .working: return \"Working\"\n"
            "        case .waiting: return \"Waiting for you\"\n"
            "        case .paused: return \"Paused\"\n"
            "        case .error: return \"Error\"\n"
            "        case .done: return \"Done\"\n"
            "        }\n"
            "    }",
            "    public var word: String {\n"
            "        switch self {\n"
            "        case .idle: return \"\"\n"
            "        case .listening: return L10n.t(\"Listening\")\n"
            "        case .thinking: return L10n.t(\"Thinking\")\n"
            "        case .working: return L10n.t(\"Working\")\n"
            "        case .waiting: return L10n.t(\"Waiting for you\")\n"
            "        case .paused: return L10n.t(\"Paused\")\n"
            "        case .error: return L10n.t(\"Error\")\n"
            "        case .done: return L10n.t(\"Done\")\n"
            "        }\n"
            "    }",
        )],
    },
    {
        "id": "onboarding-style-import",
        "file": "Sources/FreefallApp/OnboardingStyle.swift",
        "replacements": [(
            "import AppKit\nimport FreefallClient\nimport SwiftUI\n",
            "import AppKit\nimport FreefallClient\nimport FreefallCore\nimport SwiftUI\n",
        )],
    },
    {
        "id": "onboarding-a11y-helpers",
        "file": "Sources/FreefallApp/OnboardingStyle.swift",
        "replacements": [(
            "    @MainActor\n"
            "    func obControl(_ label: String, hint: String, value: String? = nil) -> some View {\n"
            "        if OBAccessibilityLog.recording { OBAccessibilityLog.entries.append(.init(label: label, hint: hint, control: true)) }\n"
            "        return accessibilityLabel(label).accessibilityHint(hint).accessibilityValue(value ?? \"\")\n"
            "    }\n"
            "\n"
            "    /// Something VoiceOver reads that is not a control (a heading, a status).\n"
            "    @MainActor\n"
            "    func obLabel(_ label: String) -> some View {\n"
            "        if OBAccessibilityLog.recording { OBAccessibilityLog.entries.append(.init(label: label, hint: nil, control: false)) }\n"
            "        return accessibilityLabel(label)\n"
            "    }",
            "    @MainActor\n"
            "    func obControl(_ label: String, hint: String, value: String? = nil) -> some View {\n"
            "        let l = L10n.t(label), h = L10n.t(hint), v = value.map { L10n.t($0) }\n"
            "        if OBAccessibilityLog.recording { OBAccessibilityLog.entries.append(.init(label: l, hint: h, control: true)) }\n"
            "        return accessibilityLabel(l).accessibilityHint(h).accessibilityValue(v ?? \"\")\n"
            "    }\n"
            "\n"
            "    /// Something VoiceOver reads that is not a control (a heading, a status).\n"
            "    @MainActor\n"
            "    func obLabel(_ label: String) -> some View {\n"
            "        let l = L10n.t(label)\n"
            "        if OBAccessibilityLog.recording { OBAccessibilityLog.entries.append(.init(label: l, hint: nil, control: false)) }\n"
            "        return accessibilityLabel(l)\n"
            "    }",
        )],
    },
    {
        "id": "onboarding-choice-card-a11y",
        "file": "Sources/FreefallApp/OnboardingStyle.swift",
        "replacements": [(
            "        .obControl(title, hint: [line, footnote].compactMap { $0 }.joined(separator: \". \"),\n"
            "                   value: selected ? \"Selected\" : \"Not selected\")",
            "        .obControl(L10n.t(title), hint: [line, footnote].compactMap { $0 }.map { L10n.t($0) }.joined(separator: \". \"),\n"
            "                   value: selected ? L10n.t(\"Selected\") : L10n.t(\"Not selected\"))",
        )],
    },
    {
        "id": "history-import",
        "file": "Sources/FreefallApp/HistoryView.swift",
        "replacements": [(
            "import FreefallClient\nimport SwiftUI\n",
            "import FreefallClient\nimport FreefallCore\nimport SwiftUI\n",
        )],
    },
    {
        "id": "buddy-views-import",
        "file": "Sources/FreefallClient/UI/BuddyViews.swift",
        "replacements": [(
            "import AppKit\nimport SwiftUI\n",
            "import AppKit\nimport FreefallCore\nimport SwiftUI\n",
        )],
    },
    {
        "id": "overlay-import",
        "file": "Sources/FreefallClient/UI/Overlay.swift",
        "replacements": [(
            "import AppKit\nimport SwiftUI\n",
            "import AppKit\nimport FreefallCore\nimport SwiftUI\n",
        )],
    },
    {
        "id": "demo-stage-import",
        "file": "Sources/FreefallClient/UI/DemoStage.swift",
        "replacements": [(
            "import AppKit\nimport SwiftUI\n",
            "import AppKit\nimport FreefallCore\nimport SwiftUI\n",
        )],
    },
    {
        "id": "settings-pointer-note",
        "file": "Sources/FreefallApp/SettingsView.swift",
        "replacements": [(
            'Text(state.pointerTolerance.note + " Used in Drive and Dry-run.")',
            'Text(L10n.t(state.pointerTolerance.note) + " " + L10n.t("Used in Drive and Dry-run."))',
        )],
    },
    {
        "id": "settings-sending-text",
        "file": "Sources/FreefallApp/SettingsView.swift",
        "replacements": [(
            'Text(state.sendingText + ".")',
            'Text(L10n.t(state.sendingText) + ".")',
        )],
    },
    {
        "id": "onboarding-sending-text",
        "file": "Sources/FreefallApp/OnboardingView.swift",
        "replacements": [(
            'Text(state.sendingText + ".")',
            'Text(L10n.t(state.sendingText) + ".")',
        )],
    },
    {
        "id": "onboarding-private-hint",
        "file": "Sources/FreefallApp/OnboardingView.swift",
        "replacements": [(
            'Text(Disclosure.privateModeHint + " Turn it on here or later in Settings > Privacy.")',
            'Text(L10n.t(Disclosure.privateModeHint) + " " + L10n.t("Turn it on here or later in Settings > Privacy."))',
        )],
    },
    {
        "id": "update-menu-title",
        "file": "Sources/FreefallApp/UpdateController.swift",
        "replacements": [(
            "        case .idle: return \"Check for Updates…\"\n"
            "        case .checking: return \"Checking for Updates…\"\n"
            "        case .available(let o): return \"Download Freefall \\(o.version)…\"\n"
            "        case .downloading(let o, let pct): return \"Downloading Freefall \\(o.version)… \\(pct)%\"\n"
            "        case .ready(let o, _): return \"Restart to Install Freefall \\(o.version)…\"\n"
            "        case .installing: return \"Installing…\"",
            "        case .idle: return L10n.t(\"Check for Updates…\")\n"
            "        case .checking: return L10n.t(\"Checking for Updates…\")\n"
            "        case .available(let o): return L10n.format(\"Download Freefall %@…\", o.version)\n"
            "        case .downloading(let o, let pct): return L10n.format(\"Downloading Freefall %@… %lld%%\", o.version, pct)\n"
            "        case .ready(let o, _): return L10n.format(\"Restart to Install Freefall %@…\", o.version)\n"
            "        case .installing: return L10n.t(\"Installing…\")",
        )],
    },
    {
        "id": "update-alert-translate",
        "file": "Sources/FreefallApp/UpdateController.swift",
        "replacements": [(
            "    func alert(_ title: String, _ info: String, buttons: [String], safeDefault: Int? = nil) -> NSApplication.ModalResponse {\n"
            "        NSApp.activate(ignoringOtherApps: true)\n"
            "        let a = NSAlert()\n"
            "        a.messageText = title\n"
            "        a.informativeText = info\n"
            "        for b in buttons { a.addButton(withTitle: b) }",
            "    func alert(_ title: String, _ info: String, buttons: [String], safeDefault: Int? = nil) -> NSApplication.ModalResponse {\n"
            "        let lTitle = L10n.t(title), lInfo = L10n.t(info), lButtons = buttons.map { L10n.t($0) }\n"
            "        NSApp.activate(ignoringOtherApps: true)\n"
            "        let a = NSAlert()\n"
            "        a.messageText = lTitle\n"
            "        a.informativeText = lInfo\n"
            "        for b in lButtons { a.addButton(withTitle: b) }",
        )],
    },
    {
        "id": "main-update-item",
        "file": "Sources/FreefallApp/main.swift",
        "replacements": [(
            'let updateItem = NSMenuItem(title: "Check for Updates…", action: nil, keyEquivalent: "")',
            'let updateItem = NSMenuItem(title: L10n.t("Check for Updates…"), action: nil, keyEquivalent: "")',
        )],
    },
    {
        "id": "main-quit-app-menu",
        "file": "Sources/FreefallApp/main.swift",
        "replacements": [(
            'appMenu.addItem(withTitle: "Quit Freefall", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")',
            'appMenu.addItem(withTitle: L10n.t("Quit Freefall"), action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")',
        )],
    },
    {
        "id": "main-edit-menu",
        "file": "Sources/FreefallApp/main.swift",
        "replacements": [
            ('let edit = NSMenu(title: "Edit")', 'let edit = NSMenu(title: L10n.t("Edit"))'),
            ('edit.addItem(withTitle: "Undo", action: Selector(("undo:")), keyEquivalent: "z")',
             'edit.addItem(withTitle: L10n.t("Undo"), action: Selector(("undo:")), keyEquivalent: "z")'),
            ('edit.addItem(withTitle: "Redo", action: Selector(("redo:")), keyEquivalent: "Z")',
             'edit.addItem(withTitle: L10n.t("Redo"), action: Selector(("redo:")), keyEquivalent: "Z")'),
            ('edit.addItem(withTitle: "Cut", action: #selector(NSText.cut(_:)), keyEquivalent: "x")',
             'edit.addItem(withTitle: L10n.t("Cut"), action: #selector(NSText.cut(_:)), keyEquivalent: "x")'),
            ('edit.addItem(withTitle: "Copy", action: #selector(NSText.copy(_:)), keyEquivalent: "c")',
             'edit.addItem(withTitle: L10n.t("Copy"), action: #selector(NSText.copy(_:)), keyEquivalent: "c")'),
            ('edit.addItem(withTitle: "Paste", action: #selector(NSText.paste(_:)), keyEquivalent: "v")',
             'edit.addItem(withTitle: L10n.t("Paste"), action: #selector(NSText.paste(_:)), keyEquivalent: "v")'),
            ('edit.addItem(withTitle: "Select All", action: #selector(NSText.selectAll(_:)), keyEquivalent: "a")',
             'edit.addItem(withTitle: L10n.t("Select All"), action: #selector(NSText.selectAll(_:)), keyEquivalent: "a")'),
        ],
    },
    {
        "id": "main-command-box-a11y",
        "file": "Sources/FreefallApp/main.swift",
        "replacements": [(
            'p.setAccessibilityLabel("Freefall command box")',
            'p.setAccessibilityLabel(L10n.t("Freefall command box"))',
        )],
    },
    {
        "id": "main-refresh-indicator",
        "file": "Sources/FreefallApp/main.swift",
        "replacements": [(
            "        let label = activity.displayLabel\n"
            "        let word = label == .idle ? \"\" : \", \\(label.word)\"\n"
            "        if state.status == .connected {\n"
            "            item.length = NSStatusItem.variableLength\n"
            "            b.imagePosition = .imageLeading\n"
            "            b.title = \" \" + state.menuBarTitle\n"
            "            b.toolTip = \"\\(state.sendingText). Hold \\(state.companion.talk.display) to talk.\"\n"
            "            b.setAccessibilityLabel(\"Freefall\\(word). \\(state.sendingText)\")\n"
            "        } else {\n"
            "            item.length = NSStatusItem.squareLength\n"
            "            b.title = \"\"\n"
            "            b.imagePosition = .imageOnly\n"
            "            b.toolTip = \"Freefall: hold \\(state.companion.talk.display) to talk. Not sending anything.\"\n"
            "            b.setAccessibilityLabel(\"Freefall\\(word)\")\n"
            "        }",
            "        let label = activity.displayLabel\n"
            "        let word = label == .idle ? \"\" : \", \\(L10n.t(label.word))\"\n"
            "        if state.status == .connected {\n"
            "            item.length = NSStatusItem.variableLength\n"
            "            b.imagePosition = .imageLeading\n"
            "            b.title = \" \" + L10n.t(state.menuBarTitle)\n"
            "            b.toolTip = L10n.format(\"%@. Hold %@ to talk.\", L10n.t(state.sendingText), state.companion.talk.display)\n"
            "            b.setAccessibilityLabel(L10n.format(\"Freefall%@. %@\", word, L10n.t(state.sendingText)))\n"
            "        } else {\n"
            "            item.length = NSStatusItem.squareLength\n"
            "            b.title = \"\"\n"
            "            b.imagePosition = .imageOnly\n"
            "            b.toolTip = L10n.format(\"Freefall: hold %@ to talk. Not sending anything.\", state.companion.talk.display)\n"
            "            b.setAccessibilityLabel(\"Freefall\\(word)\")\n"
            "        }",
        )],
    },
    {
        "id": "main-status-menu",
        "file": "Sources/FreefallApp/main.swift",
        "replacements": [
            ('let back = NSMenuItem(title: "Go back to Freefall \\(old)…", action: #selector(UpdateController.rollbackAction),',
             'let back = NSMenuItem(title: L10n.format("Go back to Freefall %@…", old), action: #selector(UpdateController.rollbackAction),'),
            ('let settings = NSMenuItem(title: "Settings…", action: #selector(openSettingsWindow), keyEquivalent: ",")',
             'let settings = NSMenuItem(title: L10n.t("Settings…"), action: #selector(openSettingsWindow), keyEquivalent: ",")'),
            ('m.addItem(withTitle: "Quit Freefall", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")',
             'm.addItem(withTitle: L10n.t("Quit Freefall"), action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")'),
        ],
    },
    {
        "id": "main-window-titles",
        "file": "Sources/FreefallApp/main.swift",
        "replacements": [
            ('            title = "Settings"', '            title = L10n.t("Settings")'),
            ('            title = "History"', '            title = L10n.t("History")'),
            ('            title = "What Freefall sends"', '            title = L10n.t("What Freefall sends")'),
        ],
    },
    {
        "id": "client-show-error-translate",
        "file": "Sources/FreefallClient/UI/BuddyModel.swift",
        "replacements": [(
            "    public func showError(_ text: String) { set(state: .error, text: CompanionNotice.fit(text)) }",
            "    public func showError(_ text: String) { set(state: .error, text: CompanionNotice.fit(L10n.t(text))) }",
        )],
    },
    {
        "id": "client-session-set-stale",
        "file": "Sources/FreefallClient/ClientSession.swift",
        "replacements": [(
            "    /// Swap the voice (Settings > Voice changed): stops the old one first.\n"
            "    public func setSpeech(_ settings: SpeechSettings?, key: () -> String?) {",
            "    /// Update the stale-frame click guard threshold live without reconnecting.\n"
            "    public func setStaleMs(_ ms: Double) {\n"
            "        history.staleMs = ms\n"
            "    }\n"
            "\n"
            "    /// Swap the voice (Settings > Voice changed): stops the old one first.\n"
            "    public func setSpeech(_ settings: SpeechSettings?, key: () -> String?) {",
        )],
    },
    {
        "id": "app-state-stale-threshold",
        "file": "Sources/FreefallApp/AppState.swift",
        "replacements": [
            (
                "    /// How much pointer motion counts as \"you took control\" in Drive and Dry-run.\n"
                "    @Published var pointerTolerance: PointerTolerance {\n"
                "        didSet {\n"
                "            defaults.set(pointerTolerance.rawValue, forKey: \"pointerTolerance\")\n"
                "            if pointerTolerance != oldValue, session != nil { connect() }  // the input tap reads it at session start\n"
                "        }\n"
                "    }",
                "    /// How much pointer motion counts as \"you took control\" in Drive and Dry-run.\n"
                "    @Published var pointerTolerance: PointerTolerance {\n"
                "        didSet {\n"
                "            defaults.set(pointerTolerance.rawValue, forKey: \"pointerTolerance\")\n"
                "            if pointerTolerance != oldValue, session != nil { connect() }  // the input tap reads it at session start\n"
                "        }\n"
                "    }\n"
                "    /// Stale-frame click guard threshold (Settings > Safety / General).\n"
                "    @Published var staleThresholdPreset: StaleThresholdPreset {\n"
                "        didSet {\n"
                "            defaults.set(staleThresholdPreset.rawValue, forKey: StaleThresholdPreset.presetDefaultsKey)\n"
                "            session?.setStaleMs(effectiveStaleMs)\n"
                "        }\n"
                "    }\n"
                "    @Published var staleThresholdCustomMs: Double {\n"
                "        didSet {\n"
                "            let clamped = StaleThresholdPreset.clampedCustomMs(staleThresholdCustomMs)\n"
                "            if clamped != staleThresholdCustomMs {\n"
                "                staleThresholdCustomMs = clamped\n"
                "                return\n"
                "            }\n"
                "            defaults.set(staleThresholdCustomMs, forKey: StaleThresholdPreset.customMsDefaultsKey)\n"
                "            session?.setStaleMs(effectiveStaleMs)\n"
                "        }\n"
                "    }\n"
                "    var effectiveStaleMs: Double {\n"
                "        staleThresholdPreset.resolvedMs(customMs: staleThresholdCustomMs)\n"
                "    }",
            ),
            (
                "        pointerTolerance = PointerTolerance(rawValue: d.string(forKey: \"pointerTolerance\") ?? \"\") ?? .standard",
                "        pointerTolerance = PointerTolerance(rawValue: d.string(forKey: \"pointerTolerance\") ?? \"\") ?? .standard\n"
                "        staleThresholdPreset = StaleThresholdPreset(rawValue: d.string(forKey: StaleThresholdPreset.presetDefaultsKey) ?? \"\") ?? .standard\n"
                "        let savedStaleMs = d.object(forKey: StaleThresholdPreset.customMsDefaultsKey) as? Double ?? StaleThresholdPreset.defaultCustomMs\n"
                "        staleThresholdCustomMs = StaleThresholdPreset.clampedCustomMs(savedStaleMs)",
            ),
            (
                "        cfg.pointerTolerance = pointerTolerance",
                "        cfg.pointerTolerance = pointerTolerance\n"
                "        cfg.staleMs = effectiveStaleMs",
            ),
        ],
    },
    {
        "id": "settings-stale-threshold",
        "file": "Sources/FreefallApp/SettingsView.swift",
        "replacements": [(
            "            }\n"
            "        }\n"
            "    }\n"
            "\n"
            "    var brainSection: some View {",
            "            }\n"
            "            StaleThresholdRow(preset: $state.staleThresholdPreset, customMs: $state.staleThresholdCustomMs)\n"
            "        }\n"
            "    }\n"
            "\n"
            "    var brainSection: some View {",
        )],
    },
]


def apply_to_text(relpath: str, text: str) -> tuple[str, list[str]]:
    """Apply all patches for one app-relative file path. Raises ValueError on anchor mismatch."""
    matched: list[str] = []
    for patch in PATCHES:
        if patch["file"] != relpath:
            continue
        for old, new in patch["replacements"]:
            n = text.count(old)
            if n != 1:
                raise ValueError(
                    f"anchor mismatch in patch {patch['id']} ({relpath}): expected 1 match, found {n}\n"
                    f"--- anchor ---\n{old[:400]}"
                )
            text = text.replace(old, new, 1)
        matched.append(patch["id"])
    return text, matched


def files_patched() -> list[str]:
    seen: list[str] = []
    for p in PATCHES:
        if p["file"] not in seen:
            seen.append(p["file"])
    return seen
