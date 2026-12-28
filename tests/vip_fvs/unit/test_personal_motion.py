import os
from pathlib import Path
import pytest

from vip_fvs.personal_motion import _decode


@pytest.mark.parametrize("fixture,base,start,end,expected", [
    ("EDIT_LIST", 12288, 0, 36864, [0, .5, 1, 1.5]),
    ("NONZERO_STREAM", 16384, 81920, 147456, [5, 5.5, 6, 6.5]),
    ("VFR", 16384, 0, 32768, [0, .625, 1, 1.5]),
])
def test_dense_native_pts(fixture, base, start, end, expected):
    path = os.environ.get(f"VIP_RC03_{fixture}_FIXTURE_PATH")
    if not path:
        pytest.skip("generated timing fixture not configured")
    window = dict(timebase_num=1, timebase_den=base, start_pts=start,
                  end_pts_exclusive=end, stream_index=0)
    frames = _decode(Path(path), window, 0)
    assert [p/base for p, _, _ in frames] == expected
    assert [slot for _, slot, _ in frames] == [0, 1, 2, 3]
    assert not _decode(Path(path), window, 10000)


def test_global_shift_estimate_separates_translation_from_local_change():
    from PIL import Image, ImageChops
    from vip_fvs.personal_motion import alignment
    import random
    rng = random.Random(87)
    source = Image.frombytes("L", (64, 64), rng.randbytes(4096)).resize((320, 320))
    moved = ImageChops.offset(source, 10, -5)
    data = alignment(source, moved)
    assert data["shift_64px"] == [2, -1]
    assert data["residual_luma"] < 1
    moved.paste(255, (110, 110, 210, 210))
    assert alignment(source, moved)["residual_luma"] > 5
    assert alignment(source, source)["shift_64px"] == [0, 0]
