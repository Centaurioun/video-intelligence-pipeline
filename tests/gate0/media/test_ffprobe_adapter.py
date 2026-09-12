from gate0.adapters.decoder import DecodedFrame, SyntheticDecoder
from gate0.inventory import RevisionRef


def test_decoder_consumes_declared_presentation_sequence_without_reordering():
    revision = RevisionRef("rev_1", "content_1", "synthetic", 4, "config")
    frames = (DecodedFrame(2, 1, 2, 0, 0, "b", b""), DecodedFrame(1, 1, 2, 1, 1, "a", b""))
    decoder = SyntheticDecoder(frames)
    assert list(decoder.iter_frames(revision, 4)) == list(frames)

