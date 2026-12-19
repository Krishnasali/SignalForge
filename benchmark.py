"""Print one row per method at a fixed, preselected calibration percentile."""
from pathlib import Path

from engine import run

if __name__ == "__main__":
    csv = (Path(__file__).parent / "web/sample.csv").read_text()
    print("method     precision   recall    F1     false alarms")
    for method in ("forest", "robust", "ensemble"):
        result = run(dict(csv=csv, method=method, quantile=98))
        m = result["metrics"]
        print(f"{method:10} {m['precision']:7.1%} {m['recall']:9.1%} "
              f"{m['f1']:7.1%} {m['fp']:8}")
