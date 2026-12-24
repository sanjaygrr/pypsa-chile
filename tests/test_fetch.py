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


@pytest.mark.parametrize("existing", [None, {"other.xlsx": {"url": "https://example.org/other.xlsx"}}, {"cached.xlsx": {"bytes": 0}}])
def test_cached_download_records_missing_source(tmp_path, monkeypatch, existing):
    import datetime as dt
    import hashlib
    import json

    raw = tmp_path / "raw"
    raw.mkdir()
    dest = raw / "cached.xlsx"
    payload = (FIXTURES / "capacity_by_region.xlsx").read_bytes()
    dest.write_bytes(payload)
    if existing is not None:
        (raw / "manifest.json").write_text(json.dumps(existing))

    def no_network(*args, **kwargs):
        raise AssertionError("network access attempted")

    monkeypatch.setattr(fetch_mod.requests, "get", no_network)
    before = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    url = "https://example.org/cached.xlsx"
    assert fetch_mod.download(url, tmp_path) == dest
    manifest = fetch_mod.load_manifest(tmp_path)
    entry = manifest[dest.name]
    assert entry["url"] == url
    assert entry["sha256"] == hashlib.sha256(payload).hexdigest()
    assert entry["bytes"] == len(payload)
    assert before <= dt.datetime.fromisoformat(entry["downloaded_utc"]) <= dt.datetime.now(dt.timezone.utc)
    if existing and "other.xlsx" in existing:
        assert manifest["other.xlsx"] == existing["other.xlsx"]
    assert fetch_mod.download(url, tmp_path).read_bytes() == payload
    assert fetch_mod.load_manifest(tmp_path) == manifest


@pytest.mark.parametrize("payload", [b"", b"<html>not found</html>"])
def test_cached_download_rejects_non_xlsx(tmp_path, payload):
    raw = tmp_path / "raw"
    raw.mkdir()
    (raw / "cached.xlsx").write_bytes(payload)
    with pytest.raises(RuntimeError, match="fetch --force"):
        fetch_mod.download("https://example.org/cached.xlsx", tmp_path)
    assert not (raw / "manifest.json").exists()


def test_generation_cache_empty_file(cfg, tmp_path):
    path = fetch_mod.generation_path(tmp_path, 2025)
    path.parent.mkdir()
    pd.DataFrame().to_csv(path, index=False, compression="gzip")
    with pytest.raises(ValueError, match="fetch --force"):
        fetch_mod.load_generation(cfg, tmp_path)
