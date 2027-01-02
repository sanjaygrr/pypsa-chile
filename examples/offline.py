"""Run one day of dispatch from the fixtures bundled with the repository."""

from pathlib import Path
from shutil import copyfile

from pypsa_chile.config import load_config
from pypsa_chile.fetch import capacity_path, generation_path
from pypsa_chile.parse import read_capacity_by_region
from pypsa_chile.report import build_report
from pypsa_chile.run import run

FIXTURES = Path(__file__).resolve().parents[1] / "tests" / "fixtures"


def main() -> None:
    # Keep the excerpt separate from the full-year cache used by fetch.
    data = Path("data/offline")
    results = Path("results/offline")
    (data / "processed").mkdir(parents=True, exist_ok=True)
    capacity = read_capacity_by_region(FIXTURES / "capacity_by_region.xlsx")
    capacity.to_csv(capacity_path(data), index=False)
    copyfile(FIXTURES / "generation_processed_excerpt.csv.gz", generation_path(data, 2025))

    # The excerpt covers October 3–6, including the two days before the run.
    cfg = load_config()
    cfg["period"] = {"start": "2025-10-06", "end": "2025-10-06"}
    cfg["thermal_availability"]["window_days"] = 2
    run(cfg, data, results)
    print(f"Report written to {build_report(results)}")


if __name__ == "__main__":
    main()
