// swift-tools-version: 6.0
import PackageDescription

let package = Package(
    name: "SourceAuthority",
    platforms: [.macOS(.v13)],
    products: [
        .library(name: "SourceAuthorityCore", targets: ["SourceAuthorityCore"]),
        .executable(name: "source-authority", targets: ["SourceAuthority"]),
    ],
    targets: [
        .target(name: "SourceAuthorityCore"),
        .executableTarget(name: "SourceAuthority", dependencies: ["SourceAuthorityCore"]),
        .testTarget(name: "SourceAuthorityCoreTests", dependencies: ["SourceAuthorityCore"]),
    ]
)
