"""One command: vendored upstream + sourced Mandiri data -> outputs/ (pack, memo, summary)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from alm_alco import pipeline  # noqa: E402

if __name__ == "__main__":
    s = pipeline.run()
    print("KPI counts:", s["kpi_counts"])
    print("NII change (IDR bn):", round(s["attribution"]["decomposition"]["nii"]["change"], 3))
