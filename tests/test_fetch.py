import pandas as pd
import pytest

from conftest import FIXTURES
from pypsa_chile import fetch as fetch_mod


@pytest.mark.parametrize("missing", ["time", "region", "tipo", "subtipo", "mwh"])
@pytest.mark.parametrize("operation", ["load", "fetch"])
def test_generation_cache_missing_column(cfg, tmp_path, monkeypatch, missing, operation):
    path = fetch_mod.generation_path(tmp_path, 2025)
    path.parent.mkdir()
    frame = pd.DataFrame({
        "time": ["2025-10-06 00:00:00"], "region": ["Atacama"],
        "tipo": ["Solar"], "subtipo": ["Fotovoltaica"], "mwh": [1.0],
    })
    frame.drop(columns=missing).to_csv(path, index=False, compression="gzip")
    monkeypatch.setattr(fetch_mod, "download", lambda *a, **k: FIXTURES / "capacity_by_region.xlsx")
    if operation == "load":
        call = fetch_mod.load_generation
    else:
        call = fetch_mod.fetch
    with pytest.raises(ValueError, match=rf"{missing}.*fetch --force"):
        call(cfg, tmp_path)


def test_load_generation_valid_schema(cfg, tmp_path):
    path = fetch_mod.generation_path(tmp_path, 2025)
    path.parent.mkdir()
    frame = pd.read_csv(FIXTURES / "generation_processed_excerpt.csv.gz")
    frame["extra"] = "kept"
    frame.to_csv(path, index=False, compression="gzip")
    loaded = fetch_mod.load_generation(cfg, tmp_path)
    assert pd.api.types.is_datetime64_any_dtype(loaded["time"])
    pd.testing.assert_frame_equal(loaded, frame.assign(time=pd.to_datetime(frame["time"])))
