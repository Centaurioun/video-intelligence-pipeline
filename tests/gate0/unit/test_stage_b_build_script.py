from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]


def test_stage_b_build_uses_swiftpm_reported_product_path():
    script = (ROOT / "scripts" / "stage-b-build-app.sh").read_text(encoding="utf-8")
    assert 'swift build -c release --package-path "$ROOT/macos/stage_b" --show-bin-path' in script
    assert 'PRODUCT="$BIN_PATH/stage-b-sandbox-runner"' in script
    assert 'cp "$PRODUCT" "$APP/Contents/MacOS/StageBSandboxRunner"' in script
