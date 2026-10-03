import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / ".orchestration/remaining-work/controller-state.json"
ATLAS = ROOT / ".orchestration/remaining-work/atlas/atlas.json"
REGISTRY = ROOT / ".orchestration/remaining-work/atlas/contract-registry.json"
PACK = ROOT / ".orchestration/remaining-work/launch-packs/batch-008/manifest.json"


def _json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_wave_008_reconciles_exact_generations_and_current_frontier():
    state = _json(STATE)
    atlas = _json(ATLAS)
    nodes = {node["id"]: node for node in atlas["nodes"]}
    expected = {
        "H3-A03": ("e37cdf509823add860fa2eb0d64b68a94ee1fba1", "01a17a500283c5f50f3545aba02ff3df49a064f2"),
        "H3-C02": ("33cfc22825970c1839e118a6f5769b593587245c", "838bed612685bf6a3de0dd769ff0fe1025ad51ed"),
        "H3-B05": ("b9e81b72142754d253ea845201eab243fbea46a7", "9e4ae0bb9410c3c15d96a630adea25b2112c8dcd"),
    }

    for task_id, (sha, tree) in expected.items():
        node = nodes[task_id]
        assert node["state"] == "VERIFY_READY"
        assert node["candidate_generation"]["sha"] == sha
        assert node["candidate_generation"]["tree"] == tree
        assert node["verification_ref"] is None

    assert nodes["H3-B04"]["state"] == "VERIFIED"
    assert nodes["H3-B04"]["candidate_generation"]["sha"] == (
        "73959e08ce962d9d21d294b29a703afc69e54009"
    )
    assert nodes["H3-A04"]["state"] != "READY"
    assert nodes["H3-C03"]["state"] != "READY"
    assert nodes["H3-E02"]["state"] == "READY"

    registry = {entry["id"]: entry for entry in _json(REGISTRY)["entries"]}
    expected_outputs = {
        "vip_fvs_cli": "7c2d0e6d1bbf7a44d6f65e993816c9a7aabb7d7b",
        "vip_fvs_coordinator": "7af1f96758ea11b9ec358c2e5b1ef4d431c3ef8c",
    }
    produced = {entry["id"]: entry["fingerprint"] for entry in nodes["H3-B05"]["produced_contracts"]}
    for contract_id, fingerprint in expected_outputs.items():
        assert produced[contract_id] == fingerprint
        assert registry[contract_id]["fingerprint"] == fingerprint
        assert registry[contract_id]["source"].endswith(
            "@b9e81b72142754d253ea845201eab243fbea46a7"
        )

    c05 = nodes["H3-C05"]
    assert c05["state"] == "PLANNED"
    assert c05["consumed_contracts"] == [
        {"id": "vip_fvs_retrieval_adapter", "fingerprint": "348bf9979e5c2e0a77e338e7cb5ff84910db2ad6"},
        {"id": "vip_fvs_coordinator", "fingerprint": expected_outputs["vip_fvs_coordinator"]},
        {"id": "canonical_contracts", "fingerprint": "c0b665d70b311dd98b7ff9f4f564b2d5750ed17b"},
        {"id": "vip_fvs_semantic_index", "fingerprint": "e81fd15ee243b59b02bace14131c9d6b39b66701"},
    ]
    assert c05["dependencies"] == [
        {"node_id": "H3-C04", "kind": "HARD_BUILD_DEPENDENCY"},
        {"node_id": "H3-B05", "kind": "HARD_BUILD_DEPENDENCY"},
    ]
    core = _json(ROOT / c05["prompt_core_ref"].replace("core.md", "core.json"))
    core_text = (ROOT / c05["prompt_core_ref"]).read_text(encoding="utf-8")
    assert core["prompt_core"]["version"] == "h3-c05-core-v1.0.2"
    assert core["prompt_core"]["sha256"] == hashlib.sha256(core_text.encode()).hexdigest()
    assert {
        item["fingerprint"]
        for item in core["prompt_core"]["consumed_contracts"]
        if item["id"] == "vip_fvs_coordinator"
    } == {expected_outputs["vip_fvs_coordinator"]}

    pack = _json(PACK)
    assert {entry["task_id"] for entry in pack["entries"]} == set(expected)
    assert {entry["lane"] for entry in pack["entries"]} == {"VERIFY"}
    assert {entry["task_id"] for entry in pack["entries"]}.isdisjoint({"H3-A04", "H3-C03", "H3-E02"})
    assert {"H3-E01", "H3-E02"}.issubset(set(pack["excluded_in_flight_task_ids"]))
    assert state["current_launch_pack_ref"] == ".orchestration/remaining-work/launch-packs/batch-008/manifest.json"
    assert state["current_launch_pack_state"] == "GENERATED_NOT_DISPATCHED"
    assert state["prompts_dispatched"] is False
