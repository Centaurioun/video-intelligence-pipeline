"""Model-free contract tests for the fake-injected SigLIP2 adapter boundary."""
from __future__ import annotations

import hashlib
import json

import numpy as np
import pytest

from persistent_local_index.model_profile import ModelProfile
from persistent_local_index import siglip2_native
from persistent_local_index.siglip2_native import (
    PINNED_SIGLIP2_BASE_ROOT,
    open_authentic_siglip2_session,
    build_authentic_siglip2_base_profile,
    AuthenticSiglip2Session,
)


def _profile(profile_id: str = "vip-v2-siglip2-base-224") -> ModelProfile:
    if profile_id == "vip-v1-siglip-base-224":
        return ModelProfile(
            profile_id=profile_id, model_id="google/siglip-base-patch16-224",
            family="siglip", frozen_revision="7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed",
            weights_sha256="2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8",
            processor_asset_digests=(("processor", "4806b21bbf8b71362f21a021f2be993f6339e67c212f776f73b03b8f12ea7980"),),
            processor_digest="4806b21bbf8b71362f21a021f2be993f6339e67c212f776f73b03b8f12ea7980",
            image_preprocessing_digest="d11ccb80f15d358a11bdb070e92e2d889005874b7db15823d5f10d9b2533b14a",
            text_preprocessing_contract="padding=max_length", image_size=224, patch_size=16,
            embedding_dim=768, output_dtype="float32", normalization="l2",
            loader_kind="siglip-v1", device_backend="cpu", precision_policy_id="v1-float32",
            precision_policy_version=1,
        )
    if profile_id == "vip-v2-siglip2-so400m-384":
        model_id, dim, size, patch = "google/siglip2-so400m-patch14-384", 1152, 384, 14
    else:
        model_id, dim, size, patch = "google/siglip2-base-patch16-224", 768, 224, 16
    assets = (("tokenizer.json", "a" * 64),)
    payload = json.dumps(
        {"identity_mapping": "vip-processor-assets-v1", "assets": [{"name": n, "sha256": d} for n, d in assets]},
        sort_keys=True, separators=(",", ":"), ensure_ascii=False,
    )
    return ModelProfile(
        profile_id=profile_id, model_id=model_id, family="siglip2",
        frozen_revision="1" * 40, weights_sha256="b" * 64,
        processor_asset_digests=assets,
        processor_digest=hashlib.sha256(payload.encode()).hexdigest(),
        image_preprocessing_digest="c" * 64,
        text_preprocessing_contract=f"{profile_id}:text-synthetic:v1",
        image_size=size, patch_size=patch, embedding_dim=dim,
        output_dtype="float32", normalization="l2", loader_kind="siglip2-auto",
        device_backend="pytorch-cpu", precision_policy_id="siglip2-fp32-compute-fp32-output",
        precision_policy_version=1,
    )


class _Fake:
    def __init__(self, dimension):
        self.dimension = dimension

    def embed_images(self, images):
        return np.ones((len(images), self.dimension), dtype=np.float32)

    def embed_texts(self, texts):
        return np.ones((len(texts), self.dimension), dtype=np.float32)


def test_factory_is_called_only_after_v2_profile_validation():
    calls = []
    profile = _profile()
    adapter = siglip2_native.create_adapter(profile, lambda value: calls.append(value) or _Fake(value.embedding_dim))
    assert calls == [profile]
    assert adapter.profile == profile


def test_invalid_profile_fails_before_injected_factory():
    calls = []
    invalid = _profile()
    object.__setattr__(invalid, "model_id", "untrusted/model")
    with pytest.raises(ValueError, match="MODEL_PROFILE_UNSUPPORTED:model_id"):
        siglip2_native.create_adapter(invalid, lambda profile: calls.append(profile))
    assert calls == []


@pytest.mark.parametrize("profile_id,dimension", [
    ("vip-v2-siglip2-base-224", 768),
    ("vip-v2-siglip2-so400m-384", 1152),
])
def test_fake_adapter_outputs_are_dimension_checked(profile_id, dimension):
    adapter = siglip2_native.create_adapter(_profile(profile_id), lambda p: _Fake(p.embedding_dim))
    assert adapter.embed_images(["synthetic-image"]).shape == (1, dimension)
    assert adapter.embed_texts(["synthetic-query"]).shape == (1, dimension)


def test_v1_profile_is_rejected_before_factory():
    calls = []
    with pytest.raises(ValueError, match="SIGLIP2_PROFILE_REQUIRED"):
        siglip2_native.create_adapter(_profile("vip-v1-siglip-base-224"), lambda p: calls.append(p))
    assert calls == []


@pytest.mark.parametrize(
    "output,match",
    [
        (np.full((1, 768), 1 + 2j), "ADAPTER_OUTPUT_VALUES_INVALID"),
        (np.ones((1, 767)), "ADAPTER_OUTPUT_SHAPE_INVALID"),
        (np.full((1, 768), np.nan), "ADAPTER_OUTPUT_VALUES_INVALID"),
        (np.full((1, 768), "not-a-number"), "ADAPTER_OUTPUT_VALUES_INVALID"),
    ],
)
def test_malformed_fake_outputs_fail_closed(output, match):
    class ReturningFake:
        def embed_images(self, images):
            return output

        def embed_texts(self, texts):
            return output

    adapter = siglip2_native.create_adapter(_profile(), lambda p: ReturningFake())
    with pytest.raises(ValueError, match=match):
        adapter.embed_images(["synthetic-image"])


@pytest.mark.parametrize("method,input_value", [
    ("embed_images", ["synthetic-image"]),
    ("embed_texts", ["synthetic-query"]),
])
def test_finite_float64_values_that_overflow_float32_are_rejected(method, input_value):
    output = np.full((1, 768), np.finfo(np.float64).max, dtype=np.float64)

    class ReturningFake:
        def embed_images(self, images):
            return output

        def embed_texts(self, texts):
            return output

    adapter = siglip2_native.create_adapter(_profile(), lambda p: ReturningFake())
    with pytest.raises(ValueError, match="ADAPTER_OUTPUT_VALUES_INVALID"):
        getattr(adapter, method)(input_value)


@pytest.mark.parametrize("method,input_value", [
    ("embed_images", ["synthetic-image"]),
    ("embed_texts", ["synthetic-query"]),
])
def test_finite_float32_adapter_output_is_returned_as_finite_float32(method, input_value):
    output = np.full((1, 768), 0.5, dtype=np.float32)

    class ReturningFake:
        def embed_images(self, images):
            return output

        def embed_texts(self, texts):
            return output

    adapter = siglip2_native.create_adapter(_profile(), lambda p: ReturningFake())
    result = getattr(adapter, method)(input_value)

    assert result.dtype == np.float32
    assert result.flags.c_contiguous
    assert np.isfinite(result).all()
    np.testing.assert_array_equal(result, output)


@pytest.mark.parametrize(
    "implementation,match",
    [
        (type("NoImageMethod", (), {"embed_texts": lambda self, texts: []})(), "ADAPTER_IMAGE_INTERFACE_REQUIRED"),
        (type("NoTextMethod", (), {"embed_images": lambda self, images: []})(), "ADAPTER_TEXT_INTERFACE_REQUIRED"),
    ],
)
def test_missing_fake_methods_are_rejected(implementation, match):
    with pytest.raises(ValueError, match=match):
        siglip2_native.create_adapter(_profile(), lambda p: implementation)


# --------------------------------------------------------------------------
# Offline Behavioral Verification Suite (Authentic SigLIP2 Base)
# --------------------------------------------------------------------------


@pytest.fixture(scope="module")
def authentic_cpu_session():
    if not PINNED_SIGLIP2_BASE_ROOT.is_dir():
        pytest.skip(f"Pinned model root not found: {PINNED_SIGLIP2_BASE_ROOT}")
    return open_authentic_siglip2_session(model_root=PINNED_SIGLIP2_BASE_ROOT, device="cpu")


def test_behavioral_processor_class_resolution():
    """Test 1: AutoProcessor resolves SiglipProcessor, SiglipImageProcessor, GemmaTokenizer."""
    if not PINNED_SIGLIP2_BASE_ROOT.is_dir():
        pytest.skip(f"Pinned model root not found: {PINNED_SIGLIP2_BASE_ROOT}")
    from transformers import AutoProcessor
    from transformers.models.siglip import SiglipProcessor, SiglipImageProcessor
    from transformers.models.gemma import GemmaTokenizer

    processor = AutoProcessor.from_pretrained(
        PINNED_SIGLIP2_BASE_ROOT, local_files_only=True, trust_remote_code=False
    )
    assert isinstance(processor, SiglipProcessor)
    assert isinstance(processor.image_processor, SiglipImageProcessor)
    assert isinstance(processor.tokenizer, GemmaTokenizer)


def test_behavioral_case_invariance(authentic_cpu_session):
    """Test 2: Case invariance between capitalized and lowercased text queries."""
    caps = authentic_cpu_session.encode_texts(["A photo of a dog"])
    lower = authentic_cpu_session.encode_texts(["a photo of a dog"])
    assert caps.shape == (1, 768)
    assert lower.shape == (1, 768)
    diff = np.max(np.abs(caps - lower))
    assert diff < 1e-5, f"Case invariance violation: diff={diff}"


def test_behavioral_special_tokens_and_padding(authentic_cpu_session):
    """Test 3: Tokenization parameters (shape=(N, 64), pad=0, eos=1, no BOS)."""
    texts = ["A photo of a red square", "hello world"]
    normalized_texts = [str(t).strip().lower() for t in texts]
    inputs = authentic_cpu_session.processor(
        text=normalized_texts,
        padding="max_length",
        max_length=64,
        truncation=True,
        return_tensors="pt",
        return_attention_mask=True,
    )
    input_ids = inputs["input_ids"]
    attention_mask = inputs["attention_mask"]

    assert input_ids.shape == (2, 64)
    assert attention_mask.shape == (2, 64)

    # GemmaTokenizer: pad=0, eos=1, bos=2
    # Verify no BOS token (2) prepended
    for row in input_ids:
        assert row[0].item() != 2, f"BOS token prepended: {row[0].item()}"

    # Verify EOS token (1) is present in each sequence
    for row in input_ids:
        assert 1 in row.tolist(), "EOS token missing from sequence"

    # Verify padding tokens are 0 and attention mask is 0 on padding
    for row_ids, row_mask in zip(input_ids, attention_mask):
        eos_idx = row_ids.tolist().index(1)
        # All tokens after EOS must be pad token 0
        for pad_id in row_ids[eos_idx + 1 :]:
            assert pad_id.item() == 0, f"Non-zero padding token: {pad_id.item()}"
        # Attention mask must be 1 for content+EOS and 0 for padding
        assert (row_mask[: eos_idx + 1] == 1).all()
        assert (row_mask[eos_idx + 1 :] == 0).all()


def test_behavioral_head_pooling_and_l2_norm(authentic_cpu_session):
    """Test 4: Output features are (N, 768), finite, non-zero float32 with L2 norm 1.0 ± 1e-5."""
    texts = ["a ballet dancer in a studio", "a sunset over the ocean"]
    rows = authentic_cpu_session.encode_texts(texts)

    assert rows.shape == (2, 768)
    assert rows.dtype == np.float32
    assert np.isfinite(rows).all()
    assert (rows != 0.0).any(axis=1).all()

    norms = np.linalg.norm(rows, axis=1)
    np.testing.assert_allclose(norms, [1.0, 1.0], atol=1e-5)


def test_behavioral_paired_semantic_alignment(authentic_cpu_session):
    """Test 5: Genuine positive semantic alignment between paired image and text."""
    from PIL import Image

    # Synthetic RGB color patches
    img_red = Image.new("RGB", (224, 224), (255, 0, 0))
    img_blue = Image.new("RGB", (224, 224), (0, 0, 255))
    img_green = Image.new("RGB", (224, 224), (0, 255, 0))

    img_vecs = authentic_cpu_session.encode_image_paths([img_red, img_blue, img_green])
    txt_vecs = authentic_cpu_session.encode_texts(["red", "blue", "green"])

    assert img_vecs.shape == (3, 768)
    assert txt_vecs.shape == (3, 768)

    # Cosine similarities
    sim = np.dot(img_vecs, txt_vecs.T)
    # Red image (row 0) should match "red" (col 0) higher than "blue" (col 1) or "green" (col 2)
    assert sim[0, 0] > sim[0, 1]
    assert sim[0, 0] > sim[0, 2]
    # Blue image (row 1) should match "blue" (col 1) higher than "red" (col 0) or "green" (col 2)
    assert sim[1, 1] > sim[1, 0]
    assert sim[1, 1] > sim[1, 2]
    # Green image (row 2) should match "green" (col 2) higher than "red" (col 0) or "blue" (col 1)
    assert sim[2, 2] > sim[2, 0]
    assert sim[2, 2] > sim[2, 1]


def test_behavioral_device_discipline():
    """Test 6: Explicit device selection (cpu and mps if available) with zero silent fallback."""
    if not PINNED_SIGLIP2_BASE_ROOT.is_dir():
        pytest.skip(f"Pinned model root not found: {PINNED_SIGLIP2_BASE_ROOT}")

    # CPU session
    cpu_sess = open_authentic_siglip2_session(model_root=PINNED_SIGLIP2_BASE_ROOT, device="cpu")
    assert cpu_sess.device == "cpu"
    assert next(cpu_sess.model.parameters()).device.type == "cpu"
    out_cpu = cpu_sess.encode_texts(["device test"])
    assert out_cpu.shape == (1, 768)

    # MPS session if MPS available
    from persistent_local_index.siglip2_native import _mps_available
    if _mps_available():
        mps_sess = open_authentic_siglip2_session(model_root=PINNED_SIGLIP2_BASE_ROOT, device="mps")
        assert mps_sess.device == "mps"
        assert next(mps_sess.model.parameters()).device.type == "mps"
        out_mps = mps_sess.encode_texts(["device test"])
        assert out_mps.shape == (1, 768)
        # Cosine similarity between CPU and MPS embeddings must be > 0.9999
        sim = float(np.dot(out_cpu[0], out_mps[0]))
        assert sim > 0.9999, f"MPS vs CPU similarity too low: {sim}"

    # Unsupported device fails closed
    with pytest.raises(ValueError, match="UNSUPPORTED_DEVICE"):
        open_authentic_siglip2_session(model_root=PINNED_SIGLIP2_BASE_ROOT, device="cuda")

    # Requesting mps when unavailable fails closed with RuntimeError
    import persistent_local_index.siglip2_native as s2n
    orig_mps = s2n._mps_available
    try:
        s2n._mps_available = lambda: False
        with pytest.raises(RuntimeError, match="MPS_REQUESTED_BUT_UNAVAILABLE"):
            open_authentic_siglip2_session(model_root=PINNED_SIGLIP2_BASE_ROOT, device="mps")
    finally:
        s2n._mps_available = orig_mps

