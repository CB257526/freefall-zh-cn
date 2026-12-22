import FreefallClient
import FreefallCore
import SwiftUI

/// Settings control for the stale-frame click guard threshold (`ClientSession.staleMs`).
struct StaleThresholdRow: View {
    @Binding var preset: StaleThresholdPreset
    @Binding var customMs: Double
    @ViewState private var customSecondsText: String

    init(preset: Binding<StaleThresholdPreset>, customMs: Binding<Double>) {
        _preset = preset
        _customMs = customMs
        let secs = StaleThresholdPreset.clampedCustomMs(customMs.wrappedValue) / 1000.0
        _customSecondsText = ViewState(initialValue: Self.formatInput(secs))
    }

    private static func formatInput(_ seconds: Double) -> String {
        if abs(seconds - seconds.rounded()) < 0.05 {
            return String(format: "%.0f", seconds.rounded())
        }
        return String(format: "%.1f", seconds)
    }

    private var activeMs: Double {
        preset.resolvedMs(customMs: customMs)
    }

    private var envOverrideActive: Bool {
        if let raw = ProcessInfo.processInfo.environment["FREEFALL_STALE_MS"]?.trimmingCharacters(in: .whitespacesAndNewlines),
           !raw.isEmpty, let v = Double(raw), v.isFinite, v > 0 {
            return true
        }
        return false
    }

    private func commitCustomText() {
        let trimmed = customSecondsText.trimmingCharacters(in: .whitespacesAndNewlines)
        if let seconds = Double(trimmed), seconds.isFinite {
            let clamped = StaleThresholdPreset.clampedCustomMs(seconds * 1000.0)
            customMs = clamped
            customSecondsText = Self.formatInput(clamped / 1000.0)
        } else {
            customSecondsText = Self.formatInput(customMs / 1000.0)
        }
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            HStack(alignment: .firstTextBaseline) {
                Text("画面过期阈值（点击防误触超时）")
                Spacer()
                Text("\(StaleThresholdPreset.formatSeconds(activeMs))（\(Int(activeMs.rounded())) ms）")
                    .font(T.mono.monospacedDigit())
                    .foregroundStyle(P.ink2)
            }

            Picker("画面过期阈值", selection: $preset) {
                ForEach(StaleThresholdPreset.allCases) { tier in
                    Text(tier.title).tag(tier)
                }
            }
            .labelsHidden()
            .pickerStyle(.segmented)

            if preset == .custom {
                HStack(spacing: 8) {
                    Text("自定义时长")
                        .font(T.callout)
                        .foregroundStyle(P.ink2)
                    TextField("秒", text: $customSecondsText)
                        .font(T.mono.monospacedDigit())
                        .textFieldStyle(.roundedBorder)
                        .frame(width: 64)
                        .onSubmit { commitCustomText() }
                    Text("秒")
                        .font(T.callout)
                        .foregroundStyle(P.ink2)
                    Stepper("", value: Binding(
                        get: { customMs / 1000.0 },
                        set: { newSec in
                            let clamped = StaleThresholdPreset.clampedCustomMs(newSec * 1000.0)
                            customMs = clamped
                            customSecondsText = Self.formatInput(clamped / 1000.0)
                        }
                    ), in: (StaleThresholdPreset.minCustomMs / 1000.0)...(StaleThresholdPreset.maxCustomMs / 1000.0), step: 0.5)
                    .labelsHidden()
                    Button("应用") { commitCustomText() }
                        .controlSize(.small)
                    Spacer()
                    Text("范围 0.5～60 秒")
                        .font(T.caption)
                        .foregroundStyle(P.ink3)
                }
                .padding(.top, 2)
            }

            Text(preset.currentSummary)
                .font(T.callout)
                .foregroundStyle(P.ink2)

            if envOverrideActive {
                Text("当前已由环境变量 FREEFALL_STALE_MS 覆盖生效。")
                    .font(T.caption)
                    .foregroundStyle(P.hold)
            }

            VStack(alignment: .leading, spacing: 3) {
                Text("各渠道推荐档位：")
                    .font(T.caption)
                    .foregroundStyle(P.ink2)
                ForEach(Array(StaleThresholdPreset.channelGuides.enumerated()), id: \.offset) { _, item in
                    Text("• \(item.tier)：\(item.detail)")
                        .font(T.caption)
                        .foregroundStyle(P.ink3)
                        .fixedSize(horizontal: false, vertical: true)
                }
            }
            .padding(8)
            .frame(maxWidth: .infinity, alignment: .leading)
            .background(RoundedRectangle(cornerRadius: 6).fill(P.surfaceSunken))
        }
        .onChange(of: customMs) { _, newValue in
            customSecondsText = Self.formatInput(newValue / 1000.0)
        }
    }
}
