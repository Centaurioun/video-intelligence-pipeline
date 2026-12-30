import json
import pytest
from vip_fvs import portable_snapshot as ps


def test_signed_transfer(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    (src / "payload").write_bytes(b"original")
    key = ps.new_key(tmp_path / "key")
    ps.seal(src, key, "library", ["payload"])
    assert ps.stage(src, tmp_path / "read", key.public_key()) == "library"
    assert (tmp_path / "read/payload").read_bytes() == b"original"
    with pytest.raises(ps.InvalidSignature):
        ps.stage(src, tmp_path / "untrusted", ps.new_key(tmp_path / "other").public_key())
    (src / "payload").write_bytes(b"modified")
    with pytest.raises(ValueError, match="DIGEST"):
        ps.stage(src, tmp_path / "corrupt", key.public_key())


@pytest.mark.parametrize("name", ["/absolute", "../test", "a/../test", "a//x", "a/./x", ""])
def test_invalid_names(name):
    with pytest.raises(ValueError):
        ps.parts(name)


def test_no_key_overwrite(tmp_path):
    ps.new_key(tmp_path / "key")
    with pytest.raises(FileExistsError):
        ps.new_key(tmp_path / "key")


def test_unpublished_on_failure(tmp_path):
    dest = tmp_path / "import"
    with pytest.raises(RuntimeError):
        with ps.publish(dest) as staging:
            staging.mkdir()
            raise RuntimeError
    assert not dest.exists()
    dest.mkdir()
    with pytest.raises(FileExistsError):
        with ps.publish(dest):
            pytest.fail("must not replace existing destination")


def test_symlink_and_hardlink_rejected(tmp_path):
    data = tmp_path / "original"
    data.write_bytes(b"data")
    (tmp_path / "link").symlink_to(data)
    with pytest.raises(OSError):
        ps.read(tmp_path, "link")
    (tmp_path / "alias").hardlink_to(data)
    with pytest.raises(ValueError, match="UNSAFE_MEMBER"):
        ps.read(tmp_path, "alias")


def test_wrong_library_not_published(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    key = ps.new_key(tmp_path / "key")
    ps.seal(src, key, "one", [])
    with pytest.raises(ValueError, match="WRONG_LIBRARY"):
        ps.import_snapshot(src, tmp_path / "other", key.public_key(), "two")
    assert not (tmp_path / "other").exists()


def test_invalid_signature_rejected(tmp_path):
    src = tmp_path / "source"
    src.mkdir()
    key = ps.new_key(tmp_path / "key")
    ps.seal(src, key, "one", [])
    (src / "snapshot.json").write_text("{}")
    with pytest.raises(ps.InvalidSignature):
        ps.stage(src, tmp_path / "dest", key.public_key())


def test_backup_history_excludes_damaged_and_unchanged(tmp_path):
    key = ps.new_key(tmp_path / "key")
    store = tmp_path / "history"
    for version in ("a", "b", "c", "c", "d"):
        source = tmp_path / "source"
        source.mkdir(exist_ok=True)
        (source / "payload").write_text(version)
        ps.seal(source, key, "library", ["payload"])
        ps.backup(source, store, key.public_key(), "library")
    versions = ps.history(store, key.public_key(), "library")
    assert [(v / "payload").read_text() for v in versions] == ["d", "c", "b"]
    (versions[0] / "payload").write_text("bad")
    assert ps.history(store, key.public_key(), "library")[0] == versions[1]


def test_publish_loses_race_to_empty_directory(tmp_path):
    dest = tmp_path / "reader"
    with pytest.raises(FileExistsError):
        with ps.publish(dest) as staging:
            staging.mkdir()
            (staging / "payload").touch()
            dest.mkdir()
    assert list(dest.iterdir()) == []


@pytest.mark.parametrize("name", ["signature", "snapshot.json"])
def test_envelope_members_reserved(tmp_path, name):
    (tmp_path / name).write_bytes(b"existing")
    with pytest.raises(ValueError, match="RESERVED"):
        ps.seal(tmp_path, ps.new_key(tmp_path / "key"), "library", [name])
    assert (tmp_path / name).read_bytes() == b"existing"


def test_all_videos_orders_ties_and_preserves_distinct_occurrences():
    from vip_fvs.portable_reader import combine
    def group(lib, score):
        return dict(library=lib, total=1, generation="g", coverage="COMPLETE",
                    hits=[dict(score=score, window_fingerprint="w", occurrence_id="occ", rank=1)])
    a, b, c = group("a", .8), group("b", .8), group("c", .9)
    out = combine([b, c, a], 3)
    assert [(x["library"], x["rank"]) for x in out["hits"]] == [("c", 1), ("a", 2), ("b", 3)]
    assert out["total"] == 3
    with pytest.raises(ValueError, match="DUPLICATE_LIBRARY"):
        combine([a, a], 2)


def test_managed_reader_recovery_and_high_water(tmp_path, monkeypatch):
    from vip_fvs import portable_store as store
    monkeypatch.setattr(ps, "validate_reader", lambda root, library: {"library": library})
    key = ps.new_key(tmp_path / "key")
    other = ps.new_key(tmp_path / "other")
    base = tmp_path / "local"
    src = tmp_path / "source"
    src.mkdir()
    def revision(seq, signer=key, text=""):
        (src / "payload").write_text(str(seq) + text)
        ps.seal(src, signer, "library", ["payload"], sequence=seq)
        return store.activate(base, src)
    store.pair(base, key.public_key(), "library")
    with pytest.raises(FileExistsError):
        store.pair(base, other.public_key(), "library")
    with pytest.raises(ps.InvalidSignature):
        revision(1, other)
    first = revision(1)
    assert revision(1) == first
    second = revision(2)
    with pytest.raises(ValueError, match="ROLLBACK"):
        revision(2, text="fork")
    (second / "payload").write_text("bad")
    with pytest.raises(ValueError):
        store.current(base)
    assert store.recoverable(base) == [first.name]
    with pytest.raises(ValueError):
        store.restore(base, second.name)
    store.restore(base, first.name)
    assert store.current(base)[0] == first
    with pytest.raises(ValueError, match="ROLLBACK"):
        revision(2)
    assert store.current(base)[0] == first
    assert revision(3) == store.current(base)[0]


def test_checkpoint_skips_unchanged_and_keeps_three(tmp_path, monkeypatch):
    from vip_fvs import portable_store as store
    key = ps.new_key(tmp_path / "key")
    base = tmp_path / "local"
    store.pair(base, key.public_key(), "library")

    def export(state, library, root, signer, *, sequence):
        root.mkdir()
        (root / "payload").write_text(state)
        ps.seal(root, signer, library, ["payload"], sequence=sequence)

    monkeypatch.setattr(ps, "export_snapshot", export)
    monkeypatch.setattr(ps, "validate_reader", lambda root, library: {})
    versions = [store.checkpoint(base, value, key) for value in "abbcd"]
    assert versions[1] == versions[2]
    assert store.recoverable(base) == [v.name for v in versions[-3:][::-1]]
    assert ps.verify(versions[-1], key.public_key())["sequence"] == 4
    with pytest.raises(ValueError, match="WRONG_PUBLISHER"):
        store.checkpoint(base, "e", ps.new_key(tmp_path / "other"))


def test_automatic_vault_rotation_and_recovery(tmp_path, monkeypatch):
    from vip_fvs import portable_backup as vault
    key = ps.new_key(tmp_path / "secret")
    base = tmp_path / "vault"
    vault.create(base, "library", key.public_key())
    extra = base / "user.jpg"
    extra.write_bytes(b"untouched")

    def export(state, library, root, signer, *, sequence):
        root.mkdir()
        (root / "index").write_text(state)
        (root / "card.jpg").write_bytes(b"shared")
        ps.seal(root, signer, library, ["index", "card.jpg"], sequence=sequence)

    monkeypatch.setattr(ps, "export_snapshot", export)
    monkeypatch.setattr(ps, "validate_reader", lambda root, library: {})
    for value in "abbcd":
        vault.save(base, value, key)
    public = key.public_key()
    assert vault.status(base, public)["versions"] == [4, 3, 2]
    assert vault.status(base, public)["objects"] == 4
    assert extra.read_bytes() == b"untouched"
    with pytest.raises(ValueError):
        vault.extract(base, public, 1, tmp_path / "removed")
    with pytest.raises(ValueError):
        vault.save(base, "e", ps.new_key(tmp_path / "other"))
    with vault.connection(base, public) as db:
        db.execute("UPDATE pieces SET data=x'00' WHERE digest=?",
                   (ps.hashlib.sha256(b"d").hexdigest(),))
    with pytest.raises(ValueError):
        vault.extract(base, public, 4, tmp_path / "bad")
    assert not (tmp_path / "bad").exists()
    vault.extract(base, public, 2, tmp_path / "good")
    assert (tmp_path / "good/index").read_text() == "b"
    assert (tmp_path / "good/card.jpg").read_bytes() == b"shared"
    with pytest.raises(ValueError):
        vault.save(base, "e", key)
    assert vault.status(base, public)["versions"] == [4, 3, 2]


def test_watch_retries_failed_publish_and_ignores_access_times(tmp_path, monkeypatch):
    from vip_fvs import portable_backup as vault
    pointer = tmp_path / "index/lib/current"
    pointer.parent.mkdir(parents=True)
    pointer.write_text("one")
    previews = tmp_path / "preview-cache/lib/manifest.json"
    previews.parent.mkdir(parents=True)
    previews.write_text('{"a":{"last_access_ns":1}}')
    calls = []
    def save(*args):
        calls.append(pointer.read_text())
        if len(calls) == 2:
            raise ValueError("NOT_READY")
        return len(calls)
    monkeypatch.setattr(vault, "save", save)
    def ticks():
        yield
        previews.write_text('{"a":{"last_access_ns":2}}')
        yield
        pointer.write_text("two")
        yield
        yield
        yield
    vault.watch(tmp_path, tmp_path, None, "lib", ticks())
    assert calls == ["one", "two", "two"]


def test_paired_query_all_reports_partial_coverage(monkeypatch):
    from vip_fvs import portable_reader as reader, portable_store
    def current(base):
        if base == "offline":
            raise FileNotFoundError("private path")
        return base, None
    monkeypatch.setattr(portable_store, "current", current)
    monkeypatch.setattr(reader, "search", lambda root, *args: dict(
        library=root, total=1, generation="g", coverage="COMPLETE", hits=[]))
    result = reader.query_all(["one", "offline"], "query", None, "VIDEO", 10)
    assert result["unavailable_readers"] == [2]
    assert result["total"] == 1
    assert "private path" not in str(result)
    with pytest.raises(ValueError, match="NO_AVAILABLE_READERS"):
        reader.query_all(["offline"], "query", None, "VIDEO", 10)


def test_contact_sheet_selects_unique_chronological_native_samples():
    from vip_fvs.portable_previews import choose
    def sample(pts, digest):
        return dict(pts=pts, timebase_num=1, timebase_den=30, render_sha256=digest,
                    sample_id=str(pts), profile="CARD")
    samples = [sample(n, str(n)) for n in reversed(range(24))]
    samples += [sample(3, "other"), sample(30, "23")]
    assert [s["pts"] for s in choose(samples, 12)] == [round(i * 23 / 11) for i in range(12)]
    assert len(choose(samples[:3], 12)) == 3
    with pytest.raises(ValueError):
        choose([], 12)


def test_registration_permissions_and_removal(tmp_path, monkeypatch):
    from vip_fvs import portable_catalog as pc
    monkeypatch.setattr(ps, "validate_reader", lambda root, library: {})
    key = ps.new_key(tmp_path / "key")
    source = tmp_path / "incoming"
    source.mkdir()
    (source / "payload").write_bytes(b"example")
    lib = "lib_" + "f"*32
    ps.seal(source, key, lib, ["payload"])
    alias = pc.register(tmp_path, source, key.public_key(), "Studio", False, False)
    assert alias != lib and pc.listing(tmp_path)[alias].name == "Studio"
    assert not pc.grants(tmp_path)
    pc.set_permissions(tmp_path, alias, True, False)
    assert alias in pc.grants(tmp_path)
    with pytest.raises(ValueError):
        pc.open_reader(tmp_path, alias, mcp=True, visual=True)
    pc.set_permissions(tmp_path, alias, True, True)
    root = pc.open_reader(tmp_path, alias, mcp=True, visual=True)
    assert (root / "payload").read_bytes() == b"example"
    pc.set_permissions(tmp_path, alias, False, False, remove=True)
    assert not pc.listing(tmp_path) and root.exists()
    with pytest.raises(ValueError):
        pc.open_reader(tmp_path, alias)
    assert pc.register(tmp_path, source, key.public_key(), "New", False, False) == alias
    assert not pc.grants(tmp_path)


def test_storage_import_and_recovery_have_independent_permissions(tmp_path, monkeypatch):
    from vip_fvs import portable_catalog as pc, portable_settings as settings
    monkeypatch.setattr(ps, "validate_reader", lambda root, library: {})
    key = ps.new_key(tmp_path / "key")
    source = tmp_path / "snapshot"
    source.mkdir()
    (source / "payload").write_bytes(b"example")
    ps.seal(source, key, "lib_" + "e" * 32, ["payload"])
    public = key.public_key()
    alias = settings.request(tmp_path, dict(action="import", source=str(source), name="Imported",
                             public=public.public_bytes_raw().hex(), search="true"))["library_id"]
    recovery = pc.register(tmp_path, source, public, "Recovered", restore=True)
    assert recovery != alias and pc.grants(tmp_path) == {alias}
    settings.request(tmp_path, dict(action="permissions", library_id=alias, visual="true"))
    assert not pc.grants(tmp_path) and not pc.listing(tmp_path)[alias].visual
    settings.request(tmp_path, dict(action="remove", library_id=alias))
    assert list(pc.listing(tmp_path)) == [recovery]


def test_portable_dispatch_enforces_session_and_reader_during_visual_call(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from vip_fvs import portable_catalog as pc, portable_mcp as bridge
    from vip_fvs._personal_mcp_session import PersonalMcpSessionPolicy
    key = "lib_" + "1" * 32
    item = pc.Reader(key, "Remote", True, True, "digest")
    grants = {key: item}
    monkeypatch.setattr(pc, "listing", lambda workspace: grants)
    monkeypatch.setattr(pc, "open_reader", lambda *args, **kw: tmp_path)
    view = SimpleNamespace(state=tmp_path / "personal", registry=None)
    ctx = SimpleNamespace(operation="library_filmstrip", args={"library_id": key},
                          session_policy=PersonalMcpSessionPolicy("test"))
    with pytest.raises(ValueError, match="LIBRARY_SCOPE_DENIED"):
        bridge.dispatch(view, [], ctx)
    ctx.session_policy = PersonalMcpSessionPolicy("test", allowed_library_ids=frozenset({key}), allow_frame_bytes=True)

    def revoke(*args, **kwargs):
        grants.clear()
        return {"images": ["hidden"]}

    monkeypatch.setattr(bridge, "overview", revoke)
    with pytest.raises(ValueError, match="LIBRARY_SCOPE_DENIED"):
        bridge.dispatch(view, [], ctx)


def test_exchange_idempotent_signed_and_closed(tmp_path, monkeypatch):
    import zipfile
    from vip_fvs import portable_exchange as exchange
    monkeypatch.setattr(ps, "validate_reader", lambda root, library: {})
    key = ps.new_key(tmp_path / "key")
    public = key.public_key()
    lib = "lib_" + "e" * 32
    root = tmp_path / "input"
    root.mkdir()
    (root / "sample").write_bytes(b"example")
    ps.seal(root, key, lib, ["sample"])
    archive = exchange.pack(root, public, tmp_path)
    before = archive.stat().st_ino
    assert exchange.pack(root, public, tmp_path).stat().st_ino == before
    exchange.unpack(archive, public, tmp_path / "received")
    assert (tmp_path / "received/sample").read_bytes() == b"example"
    with pytest.raises(ps.InvalidSignature):
        exchange.unpack(archive, ps.new_key(tmp_path / "other").public_key(), tmp_path / "failed")
    with zipfile.ZipFile(archive, "a") as z:
        z.writestr("../outside", b"invalid")
    with pytest.raises(ValueError):
        exchange.unpack(archive, public, tmp_path / "failed")
    assert not (tmp_path / "failed").exists() and not (tmp_path / "outside").exists()


def test_exchange_rejects_partial_file_and_preserves_existing_reader(tmp_path, monkeypatch):
    import zipfile
    from vip_fvs import portable_exchange as exchange
    monkeypatch.setattr(ps, "validate_reader", lambda root, library: {})
    key = ps.new_key(tmp_path / "key")
    source = tmp_path / "source"
    source.mkdir()
    (source / "matrix").write_bytes(b"matrix")
    ps.seal(source, key, "lib_" + "1" * 32, ["matrix"])
    public = key.public_key()
    archive = exchange.pack(source, public, tmp_path)
    reader = tmp_path / "reader"
    exchange.unpack(archive, public, reader)
    with pytest.raises(FileExistsError):
        exchange.unpack(archive, public, reader)
    archive.write_bytes(archive.read_bytes()[:-22])
    with pytest.raises(zipfile.BadZipFile):
        exchange.unpack(archive, public, tmp_path / "partial")
    assert not (tmp_path / "partial").exists()
    assert (reader / "matrix").read_bytes() == b"matrix"


@pytest.mark.parametrize("path", ["~/models/eg2", "absolute", "relative", "~root", "wrong-revision"])
def test_portable_model_location(tmp_path, monkeypatch, path):
    from vip_fvs._personal_delivery_jobs import load_production_config_and_settings
    from vip_fvs.eg2_candidate_identity import _PINNED_MODEL

    home = tmp_path / "second user"
    model = home / "models/eg2"
    model.mkdir(parents=True)
    monkeypatch.setenv("HOME", str(home))
    revision = _PINNED_MODEL["model_revision"]
    if path == "wrong-revision":
        revision, path = "other", str(model)
    config = tmp_path / "config"
    config.mkdir()
    (config / "runtime.json").write_text(json.dumps({
        "models": [{"path": str(model) if path == "absolute" else path, "revision": revision}],
        "authority": "PERSONAL_LOCAL", "allowed_root": None,
    }))
    if revision == "other":
        with pytest.raises(ValueError, match="MODEL_REVISION_MISMATCH"):
            load_production_config_and_settings(tmp_path)
    elif path in ("relative", "~root"):
        with pytest.raises(ValueError, match="LOCAL_MODEL_DIRECTORY_REQUIRED"):
            load_production_config_and_settings(tmp_path)
    else:
        assert load_production_config_and_settings(tmp_path)[1].model_root == model


def _cached_card(index):
    import hashlib
    import io
    from PIL import Image

    buffer = io.BytesIO()
    Image.new("RGB", (16, 10), (index * 30, 0, 0)).save(buffer, "JPEG")
    data = buffer.getvalue()
    entry = dict(derivative_id=str(index), sample_id=str(index), stream_index=0,
                 profile="CARD", window_fingerprint="window", source_revision_id="revision",
                 pts=1001 * index, timebase_num=1, timebase_den=30000,
                 render_sha256=hashlib.sha256(data).hexdigest())
    return index, entry, data


def test_reader_filmstrip_pages_and_sheet_preserve_native_instants(monkeypatch, tmp_path):
    from types import SimpleNamespace
    from vip_fvs.personal_overview import overview

    binding = dict(occurrence_id="source", source_revision_id="revision")
    window = dict(stream_index=0, window_fingerprint="window", occurrence_bindings=[binding])
    identity = SimpleNamespace(expected_coverage=[window])
    manifest = SimpleNamespace(sha256="current")
    monkeypatch.setattr(ps, "read", lambda *_: b'{"library":"original"}')
    monkeypatch.setattr(ps, "inspect", lambda *_: (manifest, identity, None))
    cards = [_cached_card(i) for i in reversed(range(6))]
    monkeypatch.setattr(ps, "preview_entries", lambda *a, **kw: iter(cards))
    args = dict(library_id="reader", generation="current", source_ref="source", stream_index=0)

    def render(operation, **options):
        return overview(None, {"reader"}, operation, {**args, **options}, snapshot=tmp_path)

    first = render("library_filmstrip")["bundle"]
    assert first["next_offset"] == 4
    last = render("library_filmstrip", frame_offset=first["next_offset"])["bundle"]
    assert last["next_offset"] is None
    sheet = render("library_contact_sheet")
    assert len(sheet["images"]) == 1
    assert sheet["bundle"]["columns"] == 4
    for frames in (first["frames"] + last["frames"], sheet["bundle"]["frames"]):
        assert [(f["pts"], f["timebase_num"], f["timebase_den"]) for f in frames] == [
            (i * 1001, 1, 30000) for i in range(6)]
    with pytest.raises(ValueError, match="STALE_GENERATION"):
        render("library_filmstrip", generation="expired", frame_offset=4)


def _noisy_card(index):
    import hashlib
    import io
    import random
    from PIL import Image

    raw = random.Random(index + 1).randbytes(256 * 160 * 3)
    buffer = io.BytesIO()
    Image.frombytes("RGB", (256, 160), raw).save(buffer, "JPEG", quality=85)
    data = buffer.getvalue()
    entry = dict(derivative_id=str(index), sample_id=str(index), stream_index=0,
                 profile="CARD", window_fingerprint="window", source_revision_id="revision",
                 pts=1001 * index, timebase_num=1, timebase_den=30000,
                 render_sha256=hashlib.sha256(data).hexdigest())
    return index, entry, data


def _stub_overview_cards(monkeypatch, cards):
    from types import SimpleNamespace
    from vip_fvs import personal_library_publication as pub

    binding = dict(occurrence_id="source", source_revision_id="revision")
    window = dict(stream_index=0, window_fingerprint="window", occurrence_bindings=[binding])
    identity = SimpleNamespace(expected_coverage=[window])
    manifest = SimpleNamespace(sha256="current")
    monkeypatch.setattr(ps, "read", lambda *_: b'{"library":"original"}')
    monkeypatch.setattr(ps, "inspect", lambda *_: (manifest, identity, None))
    monkeypatch.setattr(pub, "completed_generation", lambda *_: (manifest, identity))
    monkeypatch.setattr(ps, "preview_entries", lambda *a, **kw: iter(cards))


def test_overview_enforces_effective_budget_and_mcp_envelope_boundary(monkeypatch, tmp_path):
    from vip_fvs._personal_delivery_mcp import personal_mcp_error_response
    from vip_fvs.mcp_server import _format_visual_bundle
    from vip_fvs.personal_frame_evidence import _serialized_frame_envelope_bytes
    from vip_fvs.personal_overview import overview

    _stub_overview_cards(monkeypatch, [_cached_card(i) for i in range(6)])
    args = dict(library_id="reader", generation="current", source_ref="source", stream_index=0)
    ok = overview(None, {"reader"}, "library_contact_sheet", args, snapshot=tmp_path, max_serialized_response_bytes=65536)
    assert ok["status"] == "OK"
    assert ok["bundle"]["budget"]["max_serialized_response_bytes"] == 65536
    _, is_error = _format_visual_bundle(ok, tool_name="library_contact_sheet")
    assert is_error is False

    exact_cap = _serialized_frame_envelope_bytes(ok["bundle"], ok["images"])
    exact = overview(None, {"reader"}, "library_contact_sheet", args, snapshot=tmp_path,
                     max_serialized_response_bytes=exact_cap)
    assert exact["status"] == "OK"
    assert exact["bundle"]["budget"]["max_serialized_response_bytes"] == exact_cap

    raw_bytes = len(json.dumps(exact, ensure_ascii=False, separators=(",", ":")).encode())
    envelope_bytes = _serialized_frame_envelope_bytes(exact["bundle"], exact["images"])
    assert raw_bytes < envelope_bytes

    with pytest.raises(ValueError, match="RESPONSE_BUDGET_EXCEEDED") as exc_info:
        overview(None, {"reader"}, "library_contact_sheet", args, snapshot=tmp_path,
                 max_serialized_response_bytes=envelope_bytes - 1)
    assert personal_mcp_error_response("library_contact_sheet", exc_info.value) == {
        "status": "ERROR", "error_code": "RESPONSE_BUDGET_EXCEEDED",
    }


@pytest.mark.parametrize("bad_budget", [0, -1, True, False])
def test_overview_rejects_invalid_budget_fail_closed(monkeypatch, tmp_path, bad_budget):
    from vip_fvs.personal_overview import overview

    _stub_overview_cards(monkeypatch, [_cached_card(0)])
    args = dict(library_id="reader", generation="current", source_ref="source", stream_index=0)
    with pytest.raises(ValueError, match="RESPONSE_BUDGET_EXCEEDED"):
        overview(None, {"reader"}, "library_filmstrip", args, snapshot=tmp_path,
                 max_serialized_response_bytes=bad_budget)


@pytest.mark.parametrize("mode,operation", [
    ("live", "library_filmstrip"),
    ("live", "library_contact_sheet"),
    ("reader", "library_filmstrip"),
    ("reader", "library_contact_sheet"),
])
def test_portable_dispatch_threads_effective_policy_budget(monkeypatch, tmp_path, mode, operation):
    from types import SimpleNamespace
    from vip_fvs import portable_catalog as pc, portable_mcp as bridge
    from vip_fvs._mcp_tool_schemas import DEFAULT_MAX_SERIALIZED_RESPONSE_BYTES
    from vip_fvs._personal_delivery_mcp import McpDispatchContext, personal_mcp_error_response
    from vip_fvs._personal_mcp_session import PersonalMcpSessionPolicy
    from vip_fvs.personal_frame_evidence import FrameDisclosurePolicy

    _stub_overview_cards(monkeypatch, [_noisy_card(i) for i in range(6)])
    key = "lib_" + "2" * 32
    args = dict(library_id=key, generation="current", source_ref="source", stream_index=0)
    policy = PersonalMcpSessionPolicy("test", allowed_library_ids=frozenset({key}), allow_frame_bytes=True)
    readers = {key: pc.Reader(key, "Remote", True, True, "digest")} if mode == "reader" else {}
    ids = [key] if mode == "live" else []
    monkeypatch.setattr(pc, "listing", lambda workspace: readers)
    monkeypatch.setattr(pc, "open_reader", lambda *a, **kw: tmp_path)
    monkeypatch.setattr(bridge, "completed_generation", lambda *a: (SimpleNamespace(sha256="current"), None))
    view = SimpleNamespace(
        state=tmp_path / "personal", index=tmp_path / "index", jobs=None,
        registry=SimpleNamespace(get=lambda k: SimpleNamespace(library_id=k)),
        is_authorized=lambda item: True,
    )

    tight_ctx = McpDispatchContext(operation, args, policy, FrameDisclosurePolicy(True, 32_768), None)
    with pytest.raises(ValueError, match="RESPONSE_BUDGET_EXCEEDED") as exc_info:
        bridge.dispatch(view, ids, tight_ctx)
    assert personal_mcp_error_response(operation, exc_info.value) == {
        "status": "ERROR", "error_code": "RESPONSE_BUDGET_EXCEEDED",
    }

    fit_ctx = McpDispatchContext(operation, args, policy, FrameDisclosurePolicy(True, 200_000), None)
    fitted = bridge.dispatch(view, ids, fit_ctx)
    assert fitted["status"] == "OK"
    assert fitted["bundle"]["budget"]["max_serialized_response_bytes"] == 200_000

    bad_ctx = McpDispatchContext(operation, args, policy, FrameDisclosurePolicy(True, 0), None)
    with pytest.raises(ValueError, match="RESPONSE_BUDGET_EXCEEDED"):
        bridge.dispatch(view, ids, bad_ctx)

    legacy_ctx = SimpleNamespace(operation=operation, args=args, session_policy=policy)
    fallback = bridge.dispatch(view, ids, legacy_ctx)
    assert fallback["bundle"]["budget"]["max_serialized_response_bytes"] == DEFAULT_MAX_SERIALIZED_RESPONSE_BYTES


def test_personal_delivery_overview_tight_budget_returns_response_budget_exceeded(monkeypatch, tmp_path):
    from vip_fvs import personal_delivery, portable_catalog as pc
    from vip_fvs._personal_mcp_session import PersonalMcpSessionPolicy
    from vip_fvs.personal_frame_evidence import FrameDisclosurePolicy

    _stub_overview_cards(monkeypatch, [_noisy_card(i) for i in range(6)])
    key = "lib_" + "3" * 32
    state = tmp_path / "personal"
    state.mkdir()
    readers = {key: pc.Reader(key, "Remote", True, True, "digest")}
    monkeypatch.setattr(pc, "listing", lambda workspace: readers)
    monkeypatch.setattr(pc, "open_reader", lambda *a, **kw: tmp_path)
    session = PersonalMcpSessionPolicy("test", allowed_library_ids=frozenset({key}), allow_frame_bytes=True)
    args = dict(library_id=key, generation="current", source_ref="source", stream_index=0)
    for operation in ("library_filmstrip", "library_contact_sheet"):
        result = personal_delivery._invoke_personal_mcp_operation(
            state, None, None, operation, args,
            session_policy=session,
            frame_policy=FrameDisclosurePolicy(allow_frame_disclosure=True, max_serialized_response_bytes=32_768),
        )
        assert result == {"status": "ERROR", "error_code": "RESPONSE_BUDGET_EXCEEDED"}
