"""Regression: the text branch must request SigLIP's trained max-length padding."""
import sys
from pathlib import Path
import torch
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from gate0.adapters.siglip_local import LocalSiglipEmbeddingAdapter


class _RecordingProcessor:
    def __init__(self): self.calls = []
    def __call__(self, **kwargs):
        self.calls.append(kwargs)
        return {}


class _FakeModel:
    def get_text_features(self, **kwargs):
        class _Out:
            pooler_output = torch.ones(1, 4, dtype=torch.float32)
        return _Out()


def test_text_branch_requests_max_length_padding():
    proc = _RecordingProcessor()
    ad = LocalSiglipEmbeddingAdapter(model=_FakeModel(), processor=proc)
    ad.embed("text", "a line of ballet students standing in a dance studio")
    assert proc.calls, "text branch never called the processor"
    assert proc.calls[0].get("padding") == "max_length", (
        "TEXT_PREPROCESSING_MISSING_MAX_LENGTH_PADDING: got "
        f"padding={proc.calls[0].get('padding')!r}")
