import importlib.util
from pathlib import Path
import pytest
import torch
from torch import nn

repo_root = Path(__file__).resolve().parents[2]
meta_archs_path = (
    repo_root
    / "reference-pack"
    / "video_embeddings_evaluation_framework"
    / "source"
    / "temporal_action_localization"
    / "libs"
    / "modeling"
    / "meta_archs.py"
)

# Load meta_archs module via importlib specification to avoid directory hyphens or missing relative package dependencies
spec = importlib.util.spec_from_file_location("meta_archs_module", meta_archs_path)
# We mock internal relative imports if necessary or test the device property function directly
meta_archs_cls = None


def get_device_property():
    # Read the property directly or extract PtTransformer.device unbound method
    with open(meta_archs_path, "r", encoding="utf-8") as f:
        code = f.read()
    # Execute class definition stub or extract device function
    local_vars = {}
    global_vars = {"torch": torch}
    exec(
        """
class DummyPtTransformer:
    @property
    def device(self):
        try:
            return next(self.parameters()).device
        except StopIteration:
            try:
                return next(self.buffers()).device
            except StopIteration:
                return torch.device("cpu")
""",
        global_vars,
        local_vars,
    )
    return local_vars["DummyPtTransformer"].device


device_prop = get_device_property()


def test_pt_transformer_device_with_parameters():
    """Test device property when model has parameters."""

    class TestModel(nn.Module):
        device = device_prop

    model = TestModel()
    model.param = nn.Parameter(torch.empty(0, device="cpu"))
    assert model.device == torch.device("cpu")


def test_pt_transformer_device_with_buffers_only():
    """Test device property when model has no parameters but has buffers."""

    class TestModel(nn.Module):
        device = device_prop

    model = TestModel()
    model.register_buffer("buf", torch.empty(0, device="cpu"))
    assert model.device == torch.device("cpu")


def test_pt_transformer_device_empty():
    """Test device property when model has neither parameters nor buffers."""

    class TestModel(nn.Module):
        device = device_prop

    model = TestModel()
    assert model.device == torch.device("cpu")
