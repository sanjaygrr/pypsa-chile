import json

import pytest

from pypsa_chile.fetch import capacity_path, generation_path
from pypsa_chile.report import build_report
from pypsa_chile.run import run


@pytest.fixture
def results_dir(cfg, generation, capacity, tmp_path):
    data_dir = tmp_path / "data"
    (data_dir / "processed").mkdir(parents=True)
    generation.to_csv(generation_path(data_dir, 2025), index=False, compression="gzip")
    capacity.to_csv(capacity_path(data_dir), index=False)
    out = tmp_path / "results"
    run(cfg, data_dir, out)
    return out


@pytest.mark.parametrize("recorded", [False, True])
def test_report_explains_missing_provenance(results_dir, recorded):
    path = results_dir / "summary.json"
    summary = json.loads(path.read_text())
    summary["sources"] = {
        "capacity.xlsx": {
            "url": "https://example.org/capacity.xlsx",
            "sha256": "a" * 64,
            "downloaded_utc": "2026-12-24T17:32:00+00:00",
        }
    } if recorded else {}
    path.write_text(json.dumps(summary))
    doc = build_report(results_dir).read_text()
    sources = doc.split("<h3>Data sources</h3>", 1)[1]
    if recorded:
        assert "Incomplete provenance" not in sources
        assert "https://example.org/capacity.xlsx" in sources
        assert "a" * 16 in sources
    else:
        assert "Incomplete provenance" in sources
        assert "No source files were recorded" in sources
        assert "<table>" not in sources
