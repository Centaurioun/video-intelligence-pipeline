import SwiftUI

struct GuidedRecoveryBanner: View {
    @ObservedObject var coordinator: GuidedRecoveryCoordinator
    let isRelinkBlocked: (String?) -> Bool
    let onVerified: @MainActor (String, ManagedLibraryReply) -> Void

    @FocusState private var primaryTriggerFocused: Bool

    var body: some View {
        VStack(spacing: 0) {
            if let item = coordinator.activeItem {
                bannerContent(for: item)
                Divider()
            }
        }
        .sheet(isPresented: $coordinator.isWizardPresented) {
            GuidedRecoveryWizardView(
                coordinator: coordinator,
                isRelinkBlocked: isRelinkBlocked,
                onVerified: onVerified
            )
        }
        .onChange(of: coordinator.isWizardPresented) { wasPresented, isPresented in
            if wasPresented && !isPresented && coordinator.activeItem != nil {
                Task { @MainActor in
                    primaryTriggerFocused = true
                }
            }
        }
    }

    private func bannerContent(for item: GuidedRecoveryItem) -> some View {
        let relinkBlocked = isRelinkBlocked(item.libraryID)
        return HStack(spacing: 12) {
            statusIcon
            VStack(alignment: .leading, spacing: 2) {
                HStack(spacing: 8) {
                    Text(bannerHeadline(for: item))
                        .font(.caption.weight(.semibold))
                    if coordinator.totalPendingCount > 1 {
                        Text("\(coordinator.totalPendingCount) pending")
                            .font(.caption2.weight(.medium))
                            .padding(.horizontal, 6)
                            .padding(.vertical, 2)
                            .background(Color.orange.opacity(0.22), in: Capsule())
                            .accessibilityLabel("\(coordinator.totalPendingCount) folders need recovery")
                    }
                }
                Text(bannerSubtitle(for: item, relinkBlocked: relinkBlocked))
                    .font(.caption)
                    .foregroundStyle(isFailureState ? .red : .secondary)
                    .lineLimit(2)
            }
            Spacer(minLength: 8)
            bannerActions(for: item, relinkBlocked: relinkBlocked)
        }
        .padding(.horizontal, 16)
        .padding(.vertical, 8)
        .background(bannerTint)
        .accessibilityElement(children: .contain)
        .accessibilityLabel("Guided folder recovery banner")
    }

    @ViewBuilder
    private var statusIcon: some View {
        if coordinator.state.isBusy {
            ProgressView()
                .controlSize(.small)
                .accessibilityLabel(coordinator.state == .verifying ? "Verifying folder availability" : "Relinking folder")
        } else {
            Image(systemName: isFailureState ? "xmark.octagon.fill" : "exclamationmark.triangle.fill")
                .foregroundStyle(isFailureState ? .red : .orange)
                .accessibilityHidden(true)
        }
    }

    private func bannerActions(for item: GuidedRecoveryItem, relinkBlocked: Bool) -> some View {
        HStack(spacing: 8) {
            if item.kind == .volumeOffline {
                Button("Retry connection") {
                    Task { @MainActor in
                        _ = await coordinator.retryActiveVolume(onVerified: onVerified)
                    }
                }
                .controlSize(.small)
                .disabled(coordinator.state.isBusy)
                .accessibilityHint("Checks whether the offline folder is available again")
            }
            Button(item.libraryID != nil ? "Relink folder…" : "Reauthorize…") {
                Task { @MainActor in
                    _ = await coordinator.relinkActiveItem(
                        isRelinkBlocked: relinkBlocked,
                        onVerified: onVerified
                    )
                }
            }
            .controlSize(.small)
            .disabled(coordinator.state.isBusy || relinkBlocked)
            .accessibilityHint("Opens folder selection to restore access and verify availability")

            Button("Recovery wizard…") {
                coordinator.openWizard()
            }
            .controlSize(.small)
            .focused($primaryTriggerFocused)
            .accessibilityHint("Opens the guided step-by-step recovery dialog")

            Button("Dismiss") {
                coordinator.dismissActiveItem()
            }
            .controlSize(.small)
            .disabled(coordinator.state.isBusy)
            .accessibilityHint("Dismisses the current recovery item and advances to the next pending item")
        }
    }

    private var isFailureState: Bool {
        if case .failed = coordinator.state { return true }
        return false
    }

    private var bannerTint: Color {
        isFailureState ? Color.red.opacity(0.10) : Color.orange.opacity(0.12)
    }

    private func bannerHeadline(for item: GuidedRecoveryItem) -> String {
        switch coordinator.state {
        case .relinking:
            return "Relinking \(item.displayName)…"
        case .verifying:
            return "Verifying \(item.displayName)…"
        case .failed:
            return "Recovery failed for \(item.displayName)"
        case .volumeOffline:
            return "\(item.displayName) is offline"
        case .bookmarkDenied, .healthy:
            return "Folder access needed: \(item.displayName)"
        }
    }

    private func bannerSubtitle(for item: GuidedRecoveryItem, relinkBlocked: Bool) -> String {
        if relinkBlocked {
            return "Relink is disabled while an indexing job is active or waiting for reconciliation."
        }
        if case .failed(let message) = coordinator.state {
            return message
        }
        return item.reason
    }
}

struct GuidedRecoveryWizardView: View {
    @ObservedObject var coordinator: GuidedRecoveryCoordinator
    let isRelinkBlocked: (String?) -> Bool
    let onVerified: @MainActor (String, ManagedLibraryReply) -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: 16) {
            wizardHeader
            Divider()
            if let item = coordinator.activeItem {
                activeItemCard(for: item)
                if !coordinator.pendingItems.isEmpty {
                    pendingQueueSection
                }
                wizardActionBar(for: item)
            } else {
                healthySummary
            }
        }
        .padding(24)
        .frame(minWidth: 500, minHeight: 300)
    }

    private var wizardHeader: some View {
        HStack {
            VStack(alignment: .leading, spacing: 2) {
                Text("Guided Folder Recovery")
                    .font(.title2.weight(.semibold))
                if coordinator.totalPendingCount > 0 {
                    Text("\(coordinator.totalPendingCount) item\(coordinator.totalPendingCount == 1 ? "" : "s") remaining")
                        .font(.caption)
                        .foregroundStyle(.secondary)
                }
            }
            Spacer()
            Button("Close") {
                coordinator.closeWizard()
            }
            .keyboardShortcut(.cancelAction)
            .disabled(coordinator.state.isBusy)
        }
    }

    private func activeItemCard(for item: GuidedRecoveryItem) -> some View {
        let relinkBlocked = isRelinkBlocked(item.libraryID)
        return VStack(alignment: .leading, spacing: 10) {
            HStack(spacing: 8) {
                Text(item.displayName)
                    .font(.headline)
                Text(item.kind == .volumeOffline ? "Volume Offline" : "Access Expired")
                    .font(.caption2.weight(.medium))
                    .padding(.horizontal, 6)
                    .padding(.vertical, 2)
                    .background(Color.orange.opacity(0.18), in: Capsule())
            }
            Text(item.reason)
                .font(.callout)
                .foregroundStyle(.secondary)

            if coordinator.state.isBusy {
                HStack(spacing: 8) {
                    ProgressView()
                        .controlSize(.small)
                    Text(coordinator.state == .verifying
                         ? "Verifying library availability…"
                         : "Relinking folder and updating permissions…")
                        .font(.caption)
                        .foregroundStyle(.secondary)
                }
            } else if relinkBlocked {
                Text("Relink is temporarily blocked while an indexing job is running, cancelling, or waiting for reconciliation.")
                    .font(.caption)
                    .foregroundStyle(.orange)
            } else if case .failed(let message) = coordinator.state {
                Text(message)
                    .font(.caption)
                    .foregroundStyle(.red)
            }
        }
        .padding(14)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(Color(nsColor: .controlBackgroundColor), in: RoundedRectangle(cornerRadius: 8))
    }

    private var pendingQueueSection: some View {
        VStack(alignment: .leading, spacing: 6) {
            Text("Up next in queue (\(coordinator.pendingItems.count))")
                .font(.caption.weight(.semibold))
                .foregroundStyle(.secondary)
            ForEach(coordinator.pendingItems) { queued in
                HStack {
                    Text(queued.displayName)
                        .font(.caption)
                    Spacer()
                    Text(queued.kind == .volumeOffline ? "Offline" : "Reauthorize")
                        .font(.caption2)
                        .foregroundStyle(.secondary)
                }
            }
        }
    }

    private func wizardActionBar(for item: GuidedRecoveryItem) -> some View {
        let relinkBlocked = isRelinkBlocked(item.libraryID)
        return HStack(spacing: 10) {
            Button(item.libraryID != nil ? "Relink folder…" : "Reauthorize…") {
                Task { @MainActor in
                    _ = await coordinator.relinkActiveItem(
                        isRelinkBlocked: relinkBlocked,
                        onVerified: onVerified
                    )
                }
            }
            .keyboardShortcut(.defaultAction)
            .disabled(coordinator.state.isBusy || relinkBlocked)

            if item.kind == .volumeOffline {
                Button("Retry connection") {
                    Task { @MainActor in
                        _ = await coordinator.retryActiveVolume(onVerified: onVerified)
                    }
                }
                .disabled(coordinator.state.isBusy)
            }

            Spacer()

            Button("Skip for now") {
                coordinator.dismissActiveItem()
            }
            .disabled(coordinator.state.isBusy)
        }
    }

    private var healthySummary: some View {
        VStack(alignment: .leading, spacing: 10) {
            Label("All folders are available.", systemImage: "checkmark.circle.fill")
                .foregroundStyle(.green)
                .font(.headline)
            Button("Done") {
                coordinator.closeWizard()
            }
            .keyboardShortcut(.defaultAction)
        }
    }
}
