from extract.validate import evaluate, _get, _as_meta


class Weird:
    def get(self, key):
        raise RuntimeError("boom")


def test_get_paths():
    assert _get({"a": 1}, "a") == 1
    assert _get(Weird(), "a") is None
    assert _get(42, "a") is None


def test_as_meta():
    assert _as_meta({"x": 1}) == {"x": 1}


def test_validate_observed_none():
    meta = {"source": "official", "status": "current", "label": "x",
            "valide_de": "2026-01-01T00:00:00Z", "valide_jusqua": "2026-01-02T00:00:00Z"}
    ok, reason = evaluate(meta, None)
    assert reason == "t_obs manquant"


def test_validate_dict_str_bounds():
    meta = {"source": "official", "status": "current", "label": "x",
            "valide_de": "2026-01-01T00:00:00Z", "valide_jusqua": "2026-01-02T00:00:00Z"}
    ok, reason = evaluate(meta, "2026-01-01T00:00:00Z")
    assert ok is True
