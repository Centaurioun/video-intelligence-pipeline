// swift-tools-version: 6.0
import PackageDescription

let package = Package(
    name: "VIPDesktop",
    platforms: [.macOS(.v14)],
    products: [.executable(name: "VIPDesktop", targets: ["VIPDesktop"])],
    targets: [
        .executableTarget(name: "VIPDesktop"),
        .testTarget(name: "VIPDesktopTests", dependencies: ["VIPDesktop"]),
    ]
)
