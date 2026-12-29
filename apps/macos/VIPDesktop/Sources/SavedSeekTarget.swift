enum SavedSeekTarget {
    case point(BridgeSavedSelection)
    case window(BridgeSavedWindowReference)

    var selectionID: String {
        switch self {
        case .point(let item): item.selection_id
        case .window(let item): item.selection_id
        }
    }

    var collectionID: String {
        switch self {
        case .point(let item): item.collection_id
        case .window(let item): item.collection_id
        }
    }

    var label: String {
        switch self {
        case .point: "source"
        case .window: "WINDOW"
        }
    }

    var resolvedMessage: String {
        switch self {
        case .point: "Timing resolved · validating source clock…"
        case .window: "WINDOW timing resolved · validating source clock…"
        }
    }

    func isPresent(in points: [BridgeSavedSelection], windows: [BridgeSavedWindowReference]) -> Bool {
        switch self {
        case .point:
            points.contains { $0.selection_id == selectionID && $0.collection_id == collectionID }
        case .window:
            windows.contains { $0.selection_id == selectionID && $0.collection_id == collectionID }
        }
    }

    func matches(_ seek: BridgeSeekRequest) -> Bool {
        let source = (seek.occurrence_id, seek.source_revision_id, seek.source_sha256)
        let position = (seek.stream_index, seek.target_pts, seek.timebase_num, seek.timebase_den)
        switch self {
        case .point(let item):
            return seek.selection_kind == "POINT"
                && source == (item.occurrence_id, item.revision_id, item.source_sha256)
                && position == (item.stream_index, item.pts, item.timebase_num, item.timebase_den)
        case .window(let item):
            let key = item.hit_key
            guard let end = seek.end_pts_exclusive else { return false }
            let native = (Int64(seek.stream_index), Int64(seek.target_pts),
                          Int64(seek.timebase_num), Int64(seek.timebase_den))
            return seek.selection_kind == "WINDOW" && Int64(end) == key.endPTSExclusive
                && source == (key.occurrenceID, key.sourceRevisionID, key.sourceSHA256)
                && native == (key.streamIndex, key.startPTS, key.timebaseNum, key.timebaseDen)
        }
    }
}
