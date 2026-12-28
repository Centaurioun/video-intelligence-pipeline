import Foundation
import AVKit

extension DiscoveryModel {
    func loadCollections() {
        guard !isWorking else { return }
        let operationID = UUID()
        let contextID = startupContextID
        activeCollectionOperationID = operationID
        ensureBridgeAccessLease()
        isWorking = true
        let settings = startupSettings
        Task {
            defer { finishCollectionOperation(operationID) }
            do {
                let data = try await Task.detached { [bridge] in
                    return try await bridge.performOnIOWorker {
                        try bridge.run(settings: settings, operation: "collection_list", arguments: ["limit": 100, "offset": 0])
                    }
                }.value
                await pauseCollectionResponseForTesting()
                guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings) else { return }
                let envelope = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                guard envelope.status == "OK",
                      let result = envelope.result,
                      result.status == "OK",
                      let responseCollections = result.collections else {
                    status = envelope.error_code ?? envelope.result?.error_code
                        ?? "Collections response was incomplete; current list retained."
                    return
                }
                collections = responseCollections
                let noun = collections.count == 1 ? "collection" : "collections"
                status = "Showing \(collections.count) \(noun) on this bounded page · total coverage not reported"
            } catch {
                guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings) else { return }
                status = error.localizedDescription
            }
        }
    }

    func loadMediaStatus() {
        guard !isWorking else { return }
        let requestID = UUID()
        let contextID = startupContextID
        let settings = startupSettings
        activeMediaStatusRequestID = requestID
        isWorking = true
        mediaStatusSummary = "Checking metadata-only media status…"
        mediaOperationEligibility = [:]
        mediaStatusPresenceCounts = [:]
        mediaStatusIndexCounts = [:]
        mediaStatusPreviewCounts = [:]
        Task {
            defer {
                if activeMediaStatusRequestID == requestID {
                    activeMediaStatusRequestID = nil
                    isWorking = false
                }
            }
            do {
                let data = try await Task.detached { [bridge] in
                    try await bridge.performOnIOWorker {
                        try bridge.run(settings: settings, operation: "media_status", arguments: [:])
                    }
                }.value
#if DEBUG
                await mediaStatusResponseBarrierForTesting?()
#endif
                guard activeMediaStatusRequestID == requestID,
                      startupContextID == contextID, startupSettings == settings else { return }
                let envelope = try JSONDecoder().decode(MediaStatusBridgeEnvelope.self, from: data)
                if envelope.status == "OK", let result = envelope.result, result.status == "OK",
                   let declared = result.declared_count, let scope = result.scope,
                   scope.basis == "CURRENT_MANIFEST", scope.declared_entry_count == declared,
                   scope.archive_coverage_state == "NOT_OBSERVED",
                   let presence = Self.validatedStatusCounts(result.presence_counts, declared: declared,
                                                              allowed: ["PRESENT", "MISSING", "UNKNOWN"]),
                   let index = Self.validatedStatusCounts(result.index_counts, declared: declared,
                                                           allowed: ["INDEXED", "UNINDEXED", "NOT_INDEXED", "STALE", "INCOMPATIBLE", "UNVERIFIED", "UNKNOWN"]),
                   let preview = Self.validatedStatusCounts(result.preview_counts, declared: declared,
                                                              allowed: ["READY", "UNAVAILABLE", "NOT_OBSERVED", "UNKNOWN"]),
                   let eligibility = result.operation_eligibility {
                    mediaStatusSummary = "Media status AVAILABLE · current manifest: \(declared) declared source entries · archive coverage NOT_OBSERVED."
                    mediaOperationEligibility = eligibility
                    mediaStatusPresenceCounts = presence
                    mediaStatusIndexCounts = index
                    mediaStatusPreviewCounts = preview
                } else {
                    let status = envelope.result?.status ?? envelope.status
                    let code = envelope.result?.error_code ?? envelope.error_code ?? "MEDIA_STATUS_INVALID"
                    mediaStatusSummary = "Media status \(status) · \(code)."
                    mediaOperationEligibility = [:]
                    mediaStatusPresenceCounts = [:]
                    mediaStatusIndexCounts = [:]
                    mediaStatusPreviewCounts = [:]
                }
            } catch {
                guard activeMediaStatusRequestID == requestID,
                      startupContextID == contextID, startupSettings == settings else { return }
                mediaStatusSummary = "Media status ERROR · response rejected or unavailable (\(error.localizedDescription))."
                mediaOperationEligibility = [:]
                mediaStatusPresenceCounts = [:]
                mediaStatusIndexCounts = [:]
                mediaStatusPreviewCounts = [:]
            }
        }
    }

    private static func validatedStatusCounts(_ counts: [String: Int]?, declared: Int, allowed: Set<String>) -> [String: Int]? {
        guard let counts, declared >= 0, counts.keys.allSatisfy(allowed.contains),
              counts.values.allSatisfy({ $0 >= 0 }) else { return nil }
        var total = 0
        for count in counts.values {
            let (next, overflow) = total.addingReportingOverflow(count)
            guard !overflow else { return nil }
            total = next
        }
        return total == declared ? counts : nil
    }
}
