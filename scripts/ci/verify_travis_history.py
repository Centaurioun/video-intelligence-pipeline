"""Verify frozen Gate-0 historical commits before installing CI dependencies."""

from run_travis_synthetic_suites import verify_preserved_history


if __name__ == "__main__":
    raise SystemExit(0 if verify_preserved_history() else 1)
