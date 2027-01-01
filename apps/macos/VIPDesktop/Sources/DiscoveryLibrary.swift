import Foundation

extension DiscoveryModel {
    func loadLibrary(direction: LibraryPageDirection = .first) {
        guard !isWorking else { return }
        guard let offset = libraryPage.requestedOffset(direction) else {
            status = "No additional library page is available."
            return
        }
        let requestID = UUID()
        activeLibraryRequestID = requestID
        ensureBridgeAccessLease()
        isWorking = true
        let settings = startupSettings
        Task {
            defer {
                if activeLibraryRequestID == requestID { activeLibraryRequestID = nil }
                isWorking = false
            }
            do {
                let data = try await Task.detached { [bridge] in
                    return try await bridge.performOnIOWorker {
                        try bridge.run(settings: settings, operation: "library", arguments: ["limit": 50, "offset": offset])
                    }
                }.value
                let envelope = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                guard activeLibraryRequestID == requestID else { return }
                guard let result = envelope.result, let responseSources = result.sources else {
                    status = envelope.error_code ?? "Library response was incomplete; previous page retained."
                    return
                }
                guard libraryPresentation.applyResponse(
                    requestID: requestID.uuidString,
                    activeRequestID: activeLibraryRequestID?.uuidString ?? "",
                    envelopeStatus: envelope.status,
                    resultStatus: result.status ?? "",
                    requestedOffset: offset,
                    returnedOffset: result.offset,
                    total: result.total,
                    scope: result.scope,
                    items: responseSources
                ) else {
                    status = result.error_code ?? "Library page or scope response rejected; previous page and scope retained."
                    return
                }
                libraryPreviewPresentation.select(nil)
                status = "Page total \(libraryPage.total.map(String.init) ?? "unknown") · \(librarySnapshot.scope.disclosure) · browse does not run semantic search"
            } catch {
                if activeLibraryRequestID == requestID { status = error.localizedDescription }
            }
        }
    }

    func loadLibraryCatalog(filter requestedFilter: LibraryPageFilter? = nil,
                            direction requestedDirection: LibraryPageDirection = .first) {
        if isWorking && activeLibraryCatalogRequestID == nil { return }
        let filter = requestedFilter ?? libraryCatalogFilter
        let direction: LibraryPageDirection = filter == libraryCatalogFilter ? requestedDirection : .first
        guard let offset = libraryCatalogPage.requestedOffset(direction) else {
            status = "No additional filtered catalog page is available."
            return
        }
        let requestID = UUID()
        activeLibraryCatalogRequestID = requestID
        isWorking = true
        if filter != libraryCatalogFilter {
            status = "Catalog filter update pending; the previously accepted page remains visible."
        }
        let contextID = startupContextID
        let settings = startupSettings
        let catalogFilter = catalogArguments(filter)
        Task {
            defer {
                if activeLibraryCatalogRequestID == requestID, startupContextID == contextID {
                    activeLibraryCatalogRequestID = nil
                    isWorking = false
                }
            }
            do {
                let response = try await mediaExchange("media_catalog", arguments: [
                    "filter": catalogFilter, "limit": 50, "offset": offset,
                ], settings: settings, as: LibraryCatalogPayload.self)
#if DEBUG
                await libraryCatalogResponseBarrierForTesting?()
#endif
                guard activeLibraryCatalogRequestID == requestID,
                      startupContextID == contextID, startupSettings == settings else { return }
                acceptCatalog(response, filter: filter, offset: offset)
            } catch {
                guard activeLibraryCatalogRequestID == requestID,
                      startupContextID == contextID, startupSettings == settings else { return }
                status = "Media catalog unavailable; legacy library fallback is disabled: \(error.localizedDescription)"
            }
        }
    }

    func selectLibraryCatalogRow(_ row: LibraryCatalogRow) {
        guard row.isActionable, let key = row.source_key else { return }
        selectedLibraryCatalogKey = key
    }

    private func catalogArguments(_ filter: LibraryPageFilter) -> [String: Any] {
        var catalogFilter: [String: Any] = [:]
        let text = filter.text.trimmingCharacters(in: .whitespacesAndNewlines)
        if !text.isEmpty { catalogFilter["text"] = text }
        if let presence = filter.sourceAvailability { catalogFilter["presence"] = presence }
        if let index = filter.indexEvidenceState { catalogFilter["index_state"] = index }
        if let preview = filter.contactSheetAvailability { catalogFilter["preview_state"] = preview }
        return catalogFilter
    }

    private func acceptCatalog(_ response: (status: String, requestID: String, result: LibraryCatalogPayload?), filter: LibraryPageFilter, offset: Int) {
        guard response.status == "OK", response.result?.status == "OK",
              let result = response.result, result.offset == offset, result.limit == 50,
              result.declared_count >= 0, result.filtered_count >= 0,
              result.filtered_count <= result.declared_count,
              result.scope.basis == "CURRENT_MANIFEST",
              result.scope.declared_entry_count == result.declared_count,
              result.scope.archive_coverage_state == "NOT_OBSERVED",
              let acceptedPage = libraryCatalogPage.accepting(
                requestedOffset: offset, returnedOffset: result.offset, total: result.filtered_count,
                count: result.items.count
              ),
              result.next_offset == (offset + result.items.count < result.filtered_count
                                     ? offset + result.items.count : nil) else {
            status = "Media catalog page or CURRENT_MANIFEST scope was invalid; previous catalog page retained."
            return
        }
        libraryCatalogItems = result.items.enumerated().map { index, row in
            row.assignedRowID(offset + index)
        }
        libraryCatalogFilterState.applied = filter
        libraryCatalogPage = acceptedPage
        libraryCatalogDeclaredCount = result.declared_count
        libraryCatalogFilteredCount = result.filtered_count
        libraryCatalogNextOffset = result.next_offset
        libraryCatalogScope = .currentManifest(knownEntryCount: result.scope.declared_entry_count)
        selectedLibraryCatalogKey = nil
        selectedSource = nil
        libraryPreviewPresentation.select(nil)
        status = "Media catalog · \(acceptedPage.rangeLabel) filtered · \(result.declared_count) CURRENT_MANIFEST entries · archive coverage NOT_OBSERVED · metadata only"
    }
}
