import Foundation

struct PersonalDiscoverGuardContext: Equatable {
    enum Surface: Equatable {
        case discover
        case library
        case other
    }

    var surface: Surface
    var allVideos = false
    var readerSelection = ""
    var hasLibraries = false
    var hasReaders = false
}

struct LocalMatchHandoffContext {
    let selectedLibrary: String
    let detailGeneration: String?
    let match: AllVideosMatch
    let attempt: PersonalDiscoverGuardPolicy.HandoffAttempt
}

enum PersonalDiscoverGuardPolicy {
    enum HandoffAttempt: Equatable {
        case initial
        case afterStatusRefresh
    }

    enum StatusRefreshOutcome: Equatable {
        case succeeded
        case failed
    }

    enum LocalMatchHandoffAction: Equatable {
        case switchLibrary
        case refreshStatus
        case acceptHit
        case reportIndexChanged
    }

    static func showingAll(for context: PersonalDiscoverGuardContext) -> Bool {
        guard context.surface == .discover else { return false }
        return context.allVideos || !context.readerSelection.isEmpty
    }

    static func shouldShowBrowseControls(for context: PersonalDiscoverGuardContext) -> Bool {
        switch context.surface {
        case .discover:
            return context.hasLibraries || context.hasReaders
        case .library:
            return context.hasLibraries
        case .other:
            return false
        }
    }

    static func localMatchHandoffAction(for context: LocalMatchHandoffContext) -> LocalMatchHandoffAction {
        if context.selectedLibrary != context.match.library.id {
            return .switchLibrary
        }
        if context.detailGeneration == context.match.generation {
            return .acceptHit
        }
        return context.attempt == .initial ? .refreshStatus : .reportIndexChanged
    }
}
