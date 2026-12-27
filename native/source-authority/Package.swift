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
        .executableTarget(
            name: "EnrollmentSignalProbe",
            dependencies: ["SourceAuthorityCore"],
            path: "Tests/EnrollmentSignalProbe"
        ),
        .testTarget(
            name: "SourceAuthorityCoreTests",
            dependencies: ["SourceAuthorityCore", "EnrollmentSignalProbe"]
        ),
        .testTarget(
            name: "SourceAuthorityExecutableTests",
            dependencies: ["SourceAuthority"]
        ),
    ]
)
