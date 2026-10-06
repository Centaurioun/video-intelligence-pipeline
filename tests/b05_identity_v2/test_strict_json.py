import importlib
import math


def parser():
    try:
        module = importlib.import_module("b05_identity_v2.strict_json")
    except ModuleNotFoundError:
        return None
    return getattr(module, "parse_json_bytes", None)


def test_rejects_invalid_utf8_and_bom():
    parse = parser()
    assert callable(parse), "strict byte parser is not implemented"
    for raw in (b'{"x":"\xff"}', b'\xef\xbb\xbf{}'):
        try:
            parse(raw)
        except Exception as exc:
            assert getattr(exc, "code", None) in {"INVALID_UTF8", "UTF8_BOM"}
        else:
            raise AssertionError("invalid UTF-8/BOM accepted")


def test_rejects_duplicate_keys_at_nested_depth():
    parse = parser()
    assert callable(parse), "strict byte parser is not implemented"
    try:
        parse(b'{"outer":{"x":1,"x":2}}')
    except Exception as exc:
        assert getattr(exc, "code", None) == "DUPLICATE_KEY"
    else:
        raise AssertionError("duplicate nested key accepted")


def test_rejects_nonfinite_json_constants():
    parse = parser()
    assert callable(parse), "strict byte parser is not implemented"
    for raw in (b'NaN', b'Infinity', b'-Infinity', b'1e9999'):
        try:
            parse(raw)
        except Exception as exc:
            assert getattr(exc, "code", None) == "NONFINITE_NUMBER"
        else:
            raise AssertionError(f"non-finite value accepted: {raw!r}")


def test_accepts_unicode_without_normalization():
    parse = parser()
    assert callable(parse), "strict byte parser is not implemented"
    value = parse('{"name":"e\u0301"}'.encode())
    assert value["name"] == "e\u0301"
    assert value["name"] != "é"


def test_rejects_malformed_json():
    parse = parser()
    assert callable(parse), "strict byte parser is not implemented"
    try:
        parse(b'{')
    except Exception as exc:
        assert getattr(exc, "code", None) == "MALFORMED_JSON"
    else:
        raise AssertionError("malformed JSON accepted")
