import Foundation

/// Runtime translation table for the zh-Hans enhancement payload.
///
/// Reads JSON shards from `Freefall.app/Contents/Resources/i18n/zh-Hans/`
/// (or from `FREEFALL_L10N_DIR` during development). English is the fallback:
/// a key without a translation is returned unchanged.
public enum L10n {
    private struct RulesFile: Decodable {
        struct Rule: Decodable {
            let id: String?
            let pattern: String
            let replacement: String
        }
        let rules: [Rule]
    }

    private struct Store {
        let table: [String: String]
        let rules: [RulesFile.Rule]
    }

    private static let store: Store = loadStore()

    /// Translate one UI string. Missing keys fall back to English.
    public static func t(_ key: String) -> String {
        guard !key.isEmpty else { return key }
        if let hit = store.table[key], !hit.isEmpty {
            return hit
        }
        var out = key
        for rule in store.rules {
            guard let regex = try? NSRegularExpression(pattern: rule.pattern) else { continue }
            let full = NSRange(out.startIndex..<out.endIndex, in: out)
            guard regex.firstMatch(in: out, range: full) != nil else { continue }
            out = regex.stringByReplacingMatches(in: out, range: full, withTemplate: rule.replacement)
        }
        if out != key { return out }
        logMissing(key)
        return key
    }

    /// Translate a format template and fill its arguments with Chinese locale rules.
    public static func format(_ key: String, _ args: CVarArg...) -> String {
        String(format: t(key), locale: Locale(identifier: "zh_CN"), arguments: args)
    }

    /// True when the key has an explicit translation or matches a rule.
    public static func has(_ key: String) -> Bool {
        if let hit = store.table[key], !hit.isEmpty { return true }
        for rule in store.rules {
            guard let regex = try? NSRegularExpression(pattern: rule.pattern) else { continue }
            let full = NSRange(key.startIndex..<key.endIndex, in: key)
            if regex.firstMatch(in: key, range: full) != nil { return true }
        }
        return false
    }

    private static func loadStore() -> Store {
        let fm = FileManager.default
        var dir: URL?
        if let override = ProcessInfo.processInfo.environment["FREEFALL_L10N_DIR"], !override.isEmpty {
            dir = URL(fileURLWithPath: override, isDirectory: true)
        } else if let resources = Bundle.main.resourceURL {
            dir = resources.appendingPathComponent("i18n/zh-Hans", isDirectory: true)
        }
        guard let dir, let urls = try? fm.contentsOfDirectory(at: dir, includingPropertiesForKeys: nil) else {
            return Store(table: [:], rules: [])
        }

        var table: [String: String] = [:]
        var rules: [RulesFile.Rule] = []
        let decoder = JSONDecoder()
        for url in urls.sorted(by: { $0.lastPathComponent < $1.lastPathComponent }) where url.pathExtension == "json" {
            let name = url.lastPathComponent
            if name == "info-plist.json" { continue }
            if name == "dynamic-rules.json" {
                if let data = try? Data(contentsOf: url), let file = try? decoder.decode(RulesFile.self, from: data) {
                    rules.append(contentsOf: file.rules)
                }
                continue
            }
            if let data = try? Data(contentsOf: url), let dict = try? decoder.decode([String: String].self, from: data) {
                for (k, v) in dict where !k.isEmpty && !v.isEmpty {
                    table[k] = v
                }
            }
        }
        return Store(table: table, rules: rules)
    }

    private static func logMissing(_ key: String) {
        let env = ProcessInfo.processInfo.environment
        guard env["FREEFALL_L10N_LOG_MISSING"] == "1" else { return }
        let line = "MISSING\t" + key.replacingOccurrences(of: "\n", with: "\\n") + "\n"
        guard let data = line.data(using: .utf8) else { return }
        let path = env["FREEFALL_L10N_LOG"] ?? "/tmp/freefall-l10n-missing.log"
        let url = URL(fileURLWithPath: path)
        if !FileManager.default.fileExists(atPath: path) {
            FileManager.default.createFile(atPath: path, contents: nil)
        }
        if let handle = try? FileHandle(forWritingTo: url) {
            defer { try? handle.close() }
            _ = try? handle.seekToEnd()
            try? handle.write(contentsOf: data)
        }
    }
}
