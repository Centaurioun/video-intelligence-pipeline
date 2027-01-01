import SwiftUI
import AVKit
import AppKit
import Foundation
import CryptoKit
import CoreFoundation

@MainActor
final class DiscoveryModel: ObservableObject {
    @Published var section: WorkspaceSection = .search
    @Published var discoverSearchMode: DiscoverSearchMode = .workspace {
        didSet { if oldValue != discoverSearchMode { handleDiscoverSearchModeChange() } }
    }
    @Published var workspacePresentation = WorkspacePresentation() {
        didSet {
            guard !isApplyingSavedDesktopSettings else { return }
            workspacePreferenceStore.save(workspacePresentation)
        }
    }
    @Published var savedDesktopPresentation: WorkspacePresentation? = nil
    var isApplyingSavedDesktopSettings = false
    var hasUnsavedPresentationChanges: Bool {
        guard let savedDesktopPresentation else { return false }
        return savedDesktopPresentation != workspacePresentation
    }
    @Published var projectRoot = "" { didSet { if oldValue != projectRoot { handleStartupSettingsChange() } } }
    @Published var pythonPath = "" { didSet { if oldValue != pythonPath { handleStartupSettingsChange() } } }
    var developmentRuntimeOverride = false
    var workspaceRoot = ""
    var syntheticRecoveryConfigPath = ""
    var allowHostWorkspaceFallback = false
    @Published var manifestPath = "" { didSet { if oldValue != manifestPath { handleStartupSettingsChange() } } }
    @Published var indexRoot = "" { didSet { if oldValue != indexRoot { handleStartupSettingsChange() } } }
    @Published var modelProfilePath = "" { didSet { if oldValue != modelProfilePath { handleStartupSettingsChange() } } }
    @Published var sourceManifestPaths: [String] = [] { didSet { if oldValue != sourceManifestPaths { handleStartupSettingsChange() } } }
    @Published var expectedAttestationSHA256 = "" { didSet { if oldValue != expectedAttestationSHA256 { handleStartupSettingsChange() } } }
    @Published var allowedInventoryRoot = "" { didSet { if oldValue != allowedInventoryRoot { handleStartupSettingsChange() } } }
    @Published var attributeVerifiedOccurrences = true { didSet { if oldValue != attributeVerifiedOccurrences { handleStartupSettingsChange() } } }
    @Published var localV2Selected = false { didSet { if oldValue != localV2Selected { handleStartupSettingsChange() } } }
    @Published var localV2ConfigPath = "" { didSet { if oldValue != localV2ConfigPath { handleStartupSettingsChange() } } }
    @Published var expectedLocalV2ConfigSHA256 = "" { didSet { if oldValue != expectedLocalV2ConfigSHA256 { handleStartupSettingsChange() } } }
    @Published var actualPilotRetrievalConfiguration: ActualPilotRetrievalStartupConfiguration? = nil {
        didSet { if oldValue != actualPilotRetrievalConfiguration { handleStartupSettingsChange() } }
    }
    @Published var personalLocalRetrievalConfiguration: PersonalLocalRetrievalStartupConfiguration? = nil {
        didSet { if oldValue != personalLocalRetrievalConfiguration { handleStartupSettingsChange() } }
    }
    @Published var query = ""
    @Published var candidates: [BridgeCandidate] = []
    @Published var selectedCandidate: BridgeCandidate?
    @Published var player: AVPlayer?
    @Published var playerPresentationOwner: PlaybackPresentationOwner?
    @Published var previewStatus = "Preview not requested."
    @Published var cachedPreviewImage: NSImage?
    @Published var cachedPreviewStatus = "Cached contact sheet not requested."
    @Published var status = "Configure a synthetic manifest and index to begin."
    @Published var isWorking = false
    @Published var libraryPresentation = LibraryPagePresentation<BridgeSource, NSImage>()
    @Published var libraryCatalogItems: [LibraryCatalogRow] = []
    @Published var libraryCatalogPage: LibraryPageState = .initial
    @Published var libraryCatalogDeclaredCount: Int?
    @Published var libraryCatalogFilteredCount: Int?
    @Published var libraryCatalogFilterState = LibraryCatalogFilterState()
    var libraryCatalogFilter: LibraryPageFilter {
        get { libraryCatalogFilterState.applied }
        set { libraryCatalogFilterState.applied = newValue }
    }
    var shouldLoadLibraryCatalogOnAppear: Bool {
        libraryCatalogDeclaredCount == nil && activeLibraryCatalogRequestID == nil
    }
    @Published var selectedLibraryCatalogKey: SourceKey?
    @Published var libraryCatalogScope: LibraryScopeDisclosure = .unobserved
#if DEBUG
    var libraryCatalogResponseBarrierForTesting: (() async -> Void)?
#endif
    @Published var libraryCatalogNextOffset: Int?
    @Published var libraryPreviewPresentation = LibraryPreviewPresentation<NSImage>()
    var librarySnapshot: LibraryPageSnapshot<BridgeSource> { libraryPresentation.snapshot }
    var sources: [BridgeSource] { librarySnapshot.items }
    var libraryPage: LibraryPageState { librarySnapshot.page }
    var selectedSource: BridgeSource? {
        get { libraryPresentation.selectedItem }
        set {
            libraryPresentation.select(newValue)
            libraryPreviewPresentation.select(newValue?.presentationIdentity)
        }
    }
    var libraryPreviewImage: NSImage? {
        get { libraryPreviewPresentation.preview }
        set { libraryPreviewPresentation.setPreview(newValue, status: libraryPreviewPresentation.previewStatus) }
    }
    var libraryPreviewStatus: String {
        get { libraryPreviewPresentation.previewStatus }
        set { libraryPreviewPresentation.setPreview(libraryPreviewPresentation.preview, status: newValue) }
    }
    @Published var collections: [BridgeCollection] = []
    @Published var personalCollectionError: String? = nil
    @Published var selectedCollection: BridgeCollection?
    @Published var savedSelections: [BridgeSavedSelection] = []
    @Published var savedWindowReferences: [BridgeSavedWindowReference] = []
    @Published var newCollectionTitle = ""
    @Published var renameCollectionTitle = ""
    @Published var collectionSeekStatus: [String: String] = [:]
    @Published var mediaStatusSummary = "Media metadata status has not been checked."
    @Published var mediaOperationEligibility: [String: String] = [:]
    @Published var mediaStatusPresenceCounts: [String: Int] = [:]
    @Published var mediaStatusIndexCounts: [String: Int] = [:]
    @Published var mediaStatusPreviewCounts: [String: Int] = [:]
    @Published var indexSummary = "Index status not checked."
    @Published var indexMutationCapability = "UNAVAILABLE_WITHOUT_TRUSTED_SYNTHETIC_AUTHORIZATION"
    var indexReconciliationAuthorizedAtStartup: Bool {
        !syntheticRecoveryConfigPath.isEmpty && personalLocalLibrarySearchStartupConfiguration == nil
    }
    @Published var retrievalMode: RetrievalMode = .dense { didSet { if oldValue != retrievalMode { handleRetrievalModeChange() } } }
    @Published var hybridConfigPath = "" { didSet { if oldValue != hybridConfigPath { handleStartupSettingsChange() } } }
    @Published var videoConfigPath = "" { didSet { if oldValue != videoConfigPath { handleStartupSettingsChange() } } }
    @Published var settingsFileStatus = "Settings have not been saved yet."
    let desktopSettingsStore: DesktopSettingsStore?
    let coreStartupOverrides: CoreBridgeStartupConfiguration?
    @Published var videoHits: [BridgeVideoHit] = []
    @Published var selectedVideoHit: BridgeVideoHit?
    @Published var acknowledgedActualPilotSnapshot: BridgeMediaAcceptSnapshot?
    var acknowledgedActualPilotContextID: UUID?
    @Published var videoHitPreviews: [String: NSImage] = [:]
    @Published var videoHitPreviewStatuses: [String: String] = [:]
    var videoHitPreviewGeneration: UInt64 = 0
    @Published var personalLocalLibrarySearchCapability: PersonalLocalLibrarySearchCapability = .unconfigured
    @Published var personalLocalQuery = "" {
        didSet { if oldValue != personalLocalQuery { invalidatePersonalLocalResultsForQueryChange() } }
    }
    @Published var personalLocalTopK = 10 {
        didSet { if oldValue != personalLocalTopK { invalidatePersonalLocalResultsForQueryChange() } }
    }
    @Published var personalLocalHits: [PersonalLocalSearchHit] = []
    @Published var personalLocalStatus = "Personal Local session is not connected."
    @Published var selectedPersonalLocalHit: PersonalLocalSearchHit?
    @Published var personalLocalAcceptance: PersonalLocalSearchAcceptance?
    @Published var personalLocalCardImageIdentities: [String: MediaImageRequestIdentity] = [:]
    @Published var selectedPersonalLocalImageIdentity: MediaImageRequestIdentity?
    @Published var selectedPersonalLocalImageHitID: String?
    @Published var personalLocalMediaSamples: [String: [MediaSample]] = [:]
    @Published var personalLocalMediaSelectionIndex: [String: Int] = [:]
    @Published var personalLocalMediaStatus = "Visual preview unavailable until a local media presentation configuration is admitted."
    @Published var sourceMediaImageIdentities: [LibrarySourcePresentationIdentity: MediaImageRequestIdentity] = [:]
    @Published var sourceMediaSamples: [LibrarySourcePresentationIdentity: [MediaSample]] = [:]
    @Published var sourceMediaSelectionIndex: [LibrarySourcePresentationIdentity: Int] = [:]
    @Published var sourceMediaStatus = "Select a source to request an admitted visual."
    @Published var hybridTerminology: BridgeTerminology?
    @Published var hybridLexicalState: String?
    @Published var activeRepresentationKind = "POINT"
    @Published var activeRepresentationIsExplicit = false
    @Published var discoveryQueryPresentation = DiscoveryQueryPresentation()
    @Published var resultOrigin: DiscoveryResultOrigin?
    let bridge: PythonBridge
    let workspacePreferenceStore: WorkspacePreferenceStore
    let bookmarkStore: SecurityScopedBookmarkStore
    let accessManager: SecurityScopedAccessManager
    let openPanelPresenter: any OpenPanelPresenting
    let leaseHolder = ActiveSecurityScopedLeases()
    var resolvedBookmarkURLs: [SecurityScopedBookmarkSlot: URL] = [:]
    @Published var slotStates: [SecurityScopedBookmarkSlot: SecurityScopedSlotState] = [:]
    @Published var reauthorizationPromptQueue: [ReauthorizationPrompt] = []
    @Published var isReauthorizing = false
    var reauthorizationPrompt: ReauthorizationPrompt? {
        reauthorizationPromptQueue.first
    }
    var personalLocalLibrarySearchStartupConfiguration: PersonalLocalLibrarySearchStartupConfiguration?
    var mediaPresentationStartupConfiguration: MediaPresentationStartupConfiguration?
    var activeLibraryRequestID: UUID?
    var activeLibraryCatalogRequestID: UUID?
    var activeCollectionOperationID: UUID?
    var activeMediaStatusRequestID: UUID?
    var activeIndexManagerRequestID: UUID?
#if DEBUG
    var collectionResponseBarrierForTesting: (() async -> Void)?
    var mediaStatusResponseBarrierForTesting: (() async -> Void)?
    var indexManagerResponseBarrierForTesting: (() async -> Void)?
    func setSavedWindowReferencesForTesting(_ references: [BridgeSavedWindowReference]) { savedWindowReferences = references }
    func forgetSourceSampleImageForTesting(_ sample: MediaSample, source: BridgeSource) {
        sourceMediaSampleImageIdentities[source.presentationIdentity]?[sample.sampleID] = nil
    }
    func bindPlayerForTesting(_ player: AVPlayer, to owner: PlaybackPresentationOwner) {
        bindPlayer(player, to: owner)
    }
#endif
    var startupContextID = UUID()
    var activePersonalLocalSearchID: UUID?
    var activePersonalLocalPresentationID: UUID?
    var activePlaybackRequest: PlaybackRequestToken?
    var discoverModeContextID = UUID()
    var personalLocalInputGeneration: UInt64 = 0
    let makePlaybackPlayer: (URL) -> AVPlayer
    let seekPlaybackPlayer: @MainActor (AVPlayer, CMTime) async -> Bool
    let loadPlaybackTrackSegments: ((URL) async throws -> [PlaybackSegmentMapping])?
    var activePlaybackSeekTask: Task<Bool, Never>?
    let mediaImageCache = MediaImageCache()
    var mediaRequestGeneration: UInt64 = 0
    var livePersonalLocalMediaAcceptance: PersonalLocalSearchAcceptance?
    var acknowledgedPersonalLocalAcceptance: PersonalLocalSearchAcceptance?
    var sourceMediaRequestGeneration: UInt64 = 0
    var sourceMediaManifestCommitments: [LibrarySourcePresentationIdentity: String] = [:]
    var sourceMediaSampleImageIdentities: [LibrarySourcePresentationIdentity: [String: MediaImageRequestIdentity]] = [:]
    var sourceMediaNextOffsets: [LibrarySourcePresentationIdentity: Int] = [:]
    var sourceMediaScopeKeys: [LibrarySourcePresentationIdentity: SourceKey] = [:]
    var sourceMediaPendingSelectionIndex: [LibrarySourcePresentationIdentity: Int] = [:]
    var sourceMediaLoadingMoreIdentity: LibrarySourcePresentationIdentity?
    @Published var sourceMediaVisibleGroupIndices: [LibrarySourcePresentationIdentity: Int] = [:]
    @Published var sourceMediaVisibleGroupRevisions: [LibrarySourcePresentationIdentity: UInt64] = [:]
    @Published var hoveredSourceSampleIdentity: LibrarySourceSamplePresentationIdentity?
    @Published var sourceMediaInteractionRevision: UInt64 = 0

    var activeSearchSubmissionID: UUID?
    var activeSimilarityRequestID: UUID?
    var activeDiscoveryOperationID: UUID?

    init(
        launcherArguments: [String] = [], bridge: PythonBridge = PythonBridge(),
        makePlaybackPlayer: @escaping (URL) -> AVPlayer = { AVPlayer(url: $0) },
        seekPlaybackPlayer: @escaping @MainActor (AVPlayer, CMTime) async -> Bool = {
            player, target in
            await PlaybackController.seekWhenReady(player: player, to: target)
        },
        loadPlaybackTrackSegments: ((URL) async throws -> [PlaybackSegmentMapping])? = nil,
        workspacePreferenceDefaults: UserDefaults? = nil,
        bookmarkStore: SecurityScopedBookmarkStore? = nil,
        accessManager: SecurityScopedAccessManager = SecurityScopedAccessManager(),
        openPanelPresenter: any OpenPanelPresenting = SystemOpenPanelPresenter(),
        desktopSettingsStore: DesktopSettingsStore? = nil
    ) {
        let coreStartup = CoreBridgeStartupConfiguration.parse(arguments: launcherArguments)
        self.bridge = bridge
        let preferenceStore = WorkspacePreferenceStore(defaults: workspacePreferenceDefaults)
        self.workspacePreferenceStore = preferenceStore
        self.bookmarkStore = bookmarkStore ?? SecurityScopedBookmarkStore(defaults: workspacePreferenceDefaults)
        self.accessManager = accessManager
        self.openPanelPresenter = openPanelPresenter
        self.desktopSettingsStore = desktopSettingsStore ?? (workspacePreferenceDefaults === UserDefaults.standard
            ? (try? DesktopSettingsStore.applicationDefault()) : nil)
        self.coreStartupOverrides = coreStartup
        self.workspacePresentation = preferenceStore.load()
        self.makePlaybackPlayer = makePlaybackPlayer
        self.seekPlaybackPlayer = seekPlaybackPlayer
        self.loadPlaybackTrackSegments = loadPlaybackTrackSegments
        personalLocalLibrarySearchCapability = PersonalLocalLibrarySearchStartupConfiguration.parse(arguments: launcherArguments)
        personalLocalLibrarySearchStartupConfiguration = personalLocalLibrarySearchCapability.startupConfiguration
        mediaPresentationStartupConfiguration = MediaPresentationStartupConfiguration.parse(arguments: launcherArguments)
        if let coreStartup {
            pythonPath = coreStartup.pythonPath
            projectRoot = coreStartup.projectRoot
            manifestPath = coreStartup.manifestPath
            indexRoot = coreStartup.indexRoot
            sourceManifestPaths = coreStartup.sourceManifestPaths
            allowedInventoryRoot = coreStartup.allowedInventoryRoot
            expectedAttestationSHA256 = coreStartup.expectedAttestationSHA256
            modelProfilePath = coreStartup.modelProfilePath
            hybridConfigPath = coreStartup.hybridConfigPath
            videoConfigPath = coreStartup.videoConfigPath
            actualPilotRetrievalConfiguration = coreStartup.actualPilotRetrievalConfiguration
            personalLocalRetrievalConfiguration = coreStartup.personalLocalRetrievalConfiguration
            developmentRuntimeOverride = coreStartup.developmentRuntimeOverride
            workspaceRoot = coreStartup.workspaceRoot
            syntheticRecoveryConfigPath = coreStartup.syntheticRecoveryConfigPath
            allowHostWorkspaceFallback = coreStartup.allowHostWorkspaceFallback
            if let attributeVerifiedOccurrences = coreStartup.attributeVerifiedOccurrences {
                self.attributeVerifiedOccurrences = attributeVerifiedOccurrences
            }
            if actualPilotRetrievalConfiguration != nil || personalLocalRetrievalConfiguration != nil {
                retrievalMode = .video
            }
        }
        loadDesktopSettings(showStatus: false)
        restorePersistedSecurityScopedBookmarks()
    }

    func stopBridge() {
        clearPlayer()
        leaseHolder.releaseAll()
        accessManager.releaseAll()
        _ = bridge.stop()
    }

    deinit {
        leaseHolder.releaseAll()
        accessManager.releaseAll()
        _ = bridge.stop()
    }
}
