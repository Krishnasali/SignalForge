# SignalForge

**Python 3.12 · scikit-learn · NumPy · Canvas 2D**

Compare three ways to detect unusual machine readings. Fit on a healthy time window, calibrate a threshold on a later window and inspect errors on the remaining readings.

![Held-out anomaly scores with orange alerts and a dashed calibration threshold](preview.png)

## Run locally

Use Python 3.12. From the project folder in Windows PowerShell run

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

On Linux or macOS run

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

Open [the dashboard](http://127.0.0.1:8712/). The first installation needs access to the Python package index. Experiments run locally. Use Ctrl+C to stop the server.

## A two-minute experiment

Start with the synthetic dataset and the default 98th percentile. Look at the orange points near step 750. Hover to inspect the raw readings, then check the largest standardized sensor deviation in the alert table. Select **Robust Z** and run the experiment again. Compare false alarms and missed faults. Export the complete test scores for further analysis.

## Reference results

The seeded demo has 1,200 rows. Fit uses the first 420, calibration the next 180 and evaluation the final 600. The evaluation window contains 82 injected fault readings. These are per-reading results, so a long fault contributes multiple positives.

| Detector | Precision | Recall | F1 | False positives |
|---|---:|---:|---:|---:|
| Isolation Forest | 61.1% | 70.7% | 65.5% | 37 |
| Robust Z | 78.9% | 91.5% | 84.7% | 20 |
| Combined | 71.8% | 90.2% | 80.0% | 29 |

Several synthetic faults produce large shifts in one channel. That favors a maximum-deviation baseline. The forest also flags some unusual combinations of healthy readings. Repeatedly choosing parameters from these results turns this test window into validation data. Reserve a fresh chronological window before reporting final real-world performance.

## Data and scoring

Use the exact header below. Omit the final column and its comma for unlabeled data.

```csv
step,temperature,vibration,rpm,pressure,label
0,65.2,2.1,1510,5.1,0
1,65.4,2.2,1502,5.0,0
```

Provide 200–10,000 rows in strictly increasing step order, within 1.5 MB in the browser. All fields must be numeric and finite with absolute value at most one billion. Labels are 0 for normal and 1 for fault. Each sensor needs a nonzero median absolute deviation in the training window. Keep the first half healthy. Unlabeled data still produces scores and alerts.

- `generate.py` creates a reproducible synthetic CSV with thermal drift, vibration bursts and pressure loss.
- `engine.py` fits the first 35% of readings. The robust score is the largest absolute deviation from the channel median divided by 1.4826 times its median absolute deviation. The other score is the negative of the Isolation Forest score.
- The combined detector standardizes each score on the training window and weights the forest at 55% and the robust score at 45%. The next 15% sets a percentile threshold. Only scores strictly above it trigger alerts. Labels are used for evaluation and contamination warnings.
- `app.py` exposes a loopback JSON endpoint at `POST /api/run` accepting `csv`, `method` and `quantile`. Methods are `ensemble`, `forest` and `robust`. The browser posts CSV text to this local process. No uploaded dataset is saved by the server.

## Reproduce

Use the virtual environment's Python executable for these commands. On Windows replace `python` below with `.\.venv\Scripts\python.exe`.

```sh
python -m unittest -v
python benchmark.py
```

Run `python generate.py` to regenerate and overwrite the sample CSV. Tests cover time ordering, nonfinite inputs, label independence, calibration boundaries and metrics.

The diagnostic sensor indicates the largest robust deviation. It cannot establish root cause. This prototype scores current readings and does not predict remaining useful life. A useful next experiment is to group adjacent alerts into incidents and measure time to first detection.

## Development

Run these checks in the project directory after setup. They exercise the local web server, the browser assets and the core algorithms. The benchmark uses synthetic inputs.

```sh
python -m unittest -v
python benchmark.py
```

[Automated tests](https://github.com/Krishnasali/SignalForge/actions/workflows/tests.yml) · [Contribution guide](CONTRIBUTING.md) · [Report a bug](https://github.com/Krishnasali/SignalForge/issues/new)

## Maintainer

[Krishna Sali](https://github.com/Krishnasali) · Developed with AI assistance. This prototype uses synthetic examples and runs on the local machine.
