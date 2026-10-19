"""Unit tests for gate3.fixturegen box generator functions and recipes."""
import struct
from gate3.fixturegen import RECIPES, _elst_entries, build_recipe


def test_elst_entries_output_structure():
    media_times = [0, 125, 250, -1]
    box = _elst_entries(media_times)

    # Box layout: [4 bytes total_len][4 bytes 'elst'][1 byte version][3 bytes flags][4 bytes entry_count][12 bytes per entry]
    # Total payload size = 1 + 3 + 4 + 12 * 4 = 56 bytes.
    # Total box size = 8 + 56 = 64 bytes.
    assert len(box) == 64
    assert box[4:8] == b"elst"

    # Unpack entry count
    entry_count = struct.unpack(">I", box[12:16])[0]
    assert entry_count == len(media_times)

    # Unpack individual entries
    offset = 16
    for mt in media_times:
        segment_duration, media_time, media_rate_integer, media_rate_fraction = struct.unpack(
            ">IiHH", box[offset : offset + 12]
        )
        assert segment_duration == 0
        assert media_time == mt
        assert media_rate_integer == 1
        assert media_rate_fraction == 0
        offset += 12


def test_elst_entries_empty():
    box = _elst_entries([])
    assert box[4:8] == b"elst"
    entry_count = struct.unpack(">I", box[12:16])[0]
    assert entry_count == 0


def test_all_recipes_build():
    for name in RECIPES:
        blob = build_recipe(name)
        assert isinstance(blob, bytes)
        assert len(blob) > 0
        assert b"moov" in blob
