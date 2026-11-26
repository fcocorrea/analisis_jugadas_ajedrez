import json

import pytest

from chess_analyst.config import load_config


def test_missing_file_yields_defaults(tmp_path):
    cfg = load_config(tmp_path / "nope.json")
    assert cfg.player == "fjcorreaa"
    assert cfg.engine.depth == 18


def test_partial_file_overrides_only_given_keys(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"player": "otro", "engine": {"depth": 12}}), encoding="utf-8")
    cfg = load_config(path)
    assert cfg.player == "otro"
    assert cfg.engine.depth == 12
    assert cfg.engine.threads == 4
    assert cfg.thresholds.blunder == 15.0


@pytest.mark.parametrize(
    "raw",
    [{"jugador": "x"}, {"engine": {"profundidad": 3}}, {"thresholds": {"awful": 1}}],
)
def test_unknown_keys_fail_loudly(tmp_path, raw):
    path = tmp_path / "config.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(ValueError, match="desconocidas"):
        load_config(path)


def test_shipped_config_is_valid():
    from chess_analyst.config import CONFIG_PATH

    assert load_config(CONFIG_PATH).player == "fjcorreaa"
