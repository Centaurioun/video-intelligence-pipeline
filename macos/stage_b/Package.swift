// swift-tools-version: 5.9
import PackageDescription

let package = Package(
    name: "StageBSandboxRunner",
    platforms: [.macOS(.v13)],
    products: [.executable(name: "stage-b-sandbox-runner", targets: ["StageBSandboxRunner"])],
    targets: [
        .executableTarget(name: "StageBSandboxRunner"),
        .testTarget(name: "StageBSandboxRunnerTests", dependencies: ["StageBSandboxRunner"]),
    ]
)
