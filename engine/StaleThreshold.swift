import Foundation

/// Configurable stale-frame click guard threshold (in milliseconds).
///
/// Upstream Freefall hardcodes `ClientSession.staleMs = 1500`. When a model
/// responds in 2.5–5s (e.g. official reasoning models or third-party API relays),
/// any minor animation on screen (music progress bar, blinking text caret, or
/// Freefall's own overlay box) marks the target frame stale and rejects clicks
/// with `stale_target`. This enhancement exposes three channel-oriented presets
/// plus a custom duration in Settings > Safety / General.
public enum StaleThresholdPreset: String, CaseIterable, Identifiable, Sendable {
    case standard = "default"
    case official = "official"
    case relay = "relay"
    case custom = "custom"

    public var id: String { rawValue }

    public static let presetDefaultsKey = "staleThresholdPreset"
    public static let customMsDefaultsKey = "staleThresholdCustomMs"
    public static let defaultCustomMs: Double = 8000
    public static let minCustomMs: Double = 500
    public static let maxCustomMs: Double = 60000

    public var title: String {
        switch self {
        case .standard: return "默认档"
        case .official: return "官方订阅档"
        case .relay: return "中转站档"
        case .custom: return "自定义"
        }
    }

    public var fixedMs: Double? {
        switch self {
        case .standard: return 1500
        case .official: return 4000
        case .relay: return 8000
        case .custom: return nil
        }
    }

    public static func clampedCustomMs(_ ms: Double) -> Double {
        guard ms.isFinite else { return defaultCustomMs }
        return min(maxCustomMs, max(minCustomMs, (ms / 100).rounded() * 100))
    }

    public func resolvedMs(customMs: Double, env: [String: String] = ProcessInfo.processInfo.environment) -> Double {
        if let raw = env["FREEFALL_STALE_MS"]?.trimmingCharacters(in: .whitespacesAndNewlines),
           !raw.isEmpty, let parsed = Double(raw), parsed.isFinite, parsed > 0 {
            return Self.clampedCustomMs(parsed)
        }
        return fixedMs ?? Self.clampedCustomMs(customMs)
    }

    public static func formatSeconds(_ ms: Double) -> String {
        String(format: "%.1f 秒", ms / 1000.0)
    }

    public var currentSummary: String {
        switch self {
        case .standard:
            return "原版默认（1.5 秒）：最严格防误点，仅适合极速直连或本机模型。"
        case .official:
            return "官方订阅档（4.0 秒）：兼顾防误点与成功率，适合官方直连与订阅渠道。"
        case .relay:
            return "中转站档（8.0 秒）：大幅减少高延迟下因进度条、光标闪烁导致的点击被拒。"
        case .custom:
            return "自定义模式：可在「历史」窗口查看每步「发送」耗时，建议设为单次响应耗时的 1.5 倍左右。"
        }
    }

    /// Channel recommendations shown in Settings so users know which tier fits their setup.
    public static let channelGuides: [(tier: String, detail: String)] = [
        ("默认档（1.5 秒）", "本机 Ollama、直连极速轻量模型（单次响应 < 1.5 秒）"),
        ("官方订阅档（4.0 秒）", "OpenAI / Anthropic / Gemini 官方 API、OpenRouter、ChatGPT 订阅（Codex）（响应约 1.5～4 秒）"),
        ("中转站档（8.0 秒）", "第三方中转站 / 聚合网关、跨境代理或较慢的强视觉模型（响应约 3～8 秒）"),
    ]
}
