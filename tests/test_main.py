"""Execució completa amb sortides aïllades dels artefactes del repositori."""

import pickle

import matplotlib
import pytest

matplotlib.use("Agg")

import config
from main import main


@pytest.mark.parametrize("include_incomplete,match_count", [(False, 11564), (True, 11664)])
def test_main_outputs(tmp_path, monkeypatch, capsys, include_incomplete, match_count):
    """Les dues seleccions generen figures i models coherents sense tocar els originals."""
    monkeypatch.setattr(config, "IMG_PATH", str(tmp_path / "img"))
    monkeypatch.setattr(config, "MODEL_PATH", str(tmp_path / "model"))
    main(include_incomplete=include_incomplete)
    output = capsys.readouterr().out
    assert f"{match_count} partits;" in output
    assert len(list((tmp_path / "img").glob("*.png"))) == 10
    for clusters in (3, 4):
        # Només es carrega l'artefacte creat per aquesta mateixa prova.
        with (tmp_path / "model" / f"model_{clusters}.pkl").open("rb") as model_file:
            model = pickle.load(model_file)
        assert model["num_clusters"] == clusters
        assert len(model["kmeans"].labels_) == 47
        assert model["scaler"].n_samples_seen_ == 47
        assert model["period"] is not None
        assert "total_goals" not in model["features"]
