// swift-tools-version: 6.0
import PackageDescription
let package = Package(name: "VIPModelGroup", platforms: [.macOS(.v14)], targets: [
    .executableTarget(name: "VIPModelGroup", path: "Sources"),
    .testTarget(name: "GroupTests", dependencies: ["VIPModelGroup"], path: "Tests")
])
