import json
from unittest.mock import Mock
from zipfile import BadZipFile

import pytest

from pypsa_chile import fetch as fetch_mod


def test_corrupt_cache_with_matching_url_fails_before_parsing(cfg, tmp_path, monkeypatch):
    url = "https://example.org/capacity.xlsx"
    cfg["sources"]["capacity_by_region"] = url
    raw = tmp_path / "raw"
    raw.mkdir()
    cached = raw / "capacity.xlsx"
    cached.write_bytes(b"<html>not found</html>")
    (raw / "manifest.json").write_text(json.dumps({cached.name: {"url": url}}))

    reader = Mock(wraps=fetch_mod.read_capacity_by_region)
    monkeypatch.setattr(fetch_mod, "read_capacity_by_region", reader)
    with pytest.raises((RuntimeError, BadZipFile)) as error:
        fetch_mod.fetch(cfg, tmp_path)

    reader.assert_not_called()
    assert isinstance(error.value, RuntimeError)
    assert "fetch --force" in str(error.value)
