"""One-class telemetry monitoring with a chronological calibration split."""
import csv
import io

import numpy as np
from sklearn.ensemble import IsolationForest

FEATURES = ("temperature", "vibration", "rpm", "pressure")


def parse(text):
    if not isinstance(text, str):
        raise ValueError("Provide CSV text.")
    reader = csv.reader(io.StringIO(text.lstrip("\ufeff")))
    fields = ["step", *FEATURES]
    header = next(reader, [])
    labeled = header == fields + ["label"]
    if not labeled and header != fields:
        raise ValueError("Expected step,temperature,vibration,rpm,pressure and optional label.")
    records = []
    for line, row in enumerate(reader, 2):
        if not row:
            continue
        if len(records) >= 10000 or len(row) != len(header):
            raise ValueError(f"Check row {line}. Limit is 10,000 records with matching columns.")
        try:
            values = [float(field) for field in row]
        except ValueError:
            raise ValueError(f"Row {line} has a non-numeric field.") from None
        if not all(abs(value) <= 1e9 for value in values):
            raise ValueError(f"Check numeric range on row {line}.")
        if records and records[-1][0] >= values[0]:
            raise ValueError("Steps must increase strictly.")
        if labeled and values[-1] not in (0, 1):
            raise ValueError("Labels must be 0 or 1.")
        records.append(values)
    if len(records) < 200:
        raise ValueError("Provide at least 200 rows.")
    data = np.asarray(records)
    return data[:, 0], data[:, 1:5], data[:, 5].astype(int) if labeled else None


def metrics(truth, alerts):
    if truth is None:
        return None
    tp = int(np.sum(alerts & (truth == 1)))
    fp = int(np.sum(alerts & (truth == 0)))
    fn = int(np.sum(~alerts & (truth == 1)))
    tn = len(truth) - tp - fp - fn
    return dict(tp=tp, fp=fp, fn=fn, tn=tn,
                precision=tp / max(1, tp + fp), recall=tp / max(1, tp + fn),
                f1=2 * tp / max(1, 2 * tp + fp + fn))


def run(payload):
    steps, values, labels = parse(payload.get("csv"))
    q = float(payload.get("quantile", 98))
    if not 90 <= q <= 99.9:
        raise ValueError("Percentile must be between 90 and 99.9.")
    n = len(steps)
    train, test = int(n * .35), int(n * .5)
    baseline = values[:train]
    center = np.median(baseline, axis=0)
    mad = 1.4826 * np.median(np.abs(baseline - center), axis=0)
    if np.any(mad < 1e-8):
        raise ValueError("Each sensor must vary in the training period.")
    z = np.abs(values - center) / mad
    # Scale both scores against training data before late fusion.
    def normalize(score):
        ref = score[:train]
        return (score - ref.mean()) / max(ref.std(), 1e-8)

    robust = z.max(axis=1)
    method = payload.get("method", "ensemble")
    if method == "robust":
        scores = robust
    elif method in ("forest", "ensemble"):
        forest = IsolationForest(n_estimators=120, random_state=17, n_jobs=1)
        forest.fit(baseline)
        isolation = -forest.score_samples(values)
        scores = isolation if method == "forest" else (
            .55 * normalize(isolation) + .45 * normalize(robust))
    else:
        raise ValueError("Unknown model.")
    threshold = float(np.percentile(scores[train:test], q))
    alerts = scores[test:] > threshold
    truth = labels[test:] if labels is not None else None
    records = []
    for i in range(test, n):
        sensor = int(z[i].argmax())
        records.append(dict(step=float(steps[i]), score=float(scores[i]),
                            alert=bool(alerts[i-test]), sensor=FEATURES[sensor],
                            deviation=round(float(z[i, sensor]), 2),
                            values=values[i].tolist(),
                            label=int(labels[i]) if labels is not None else None))
    return dict(train=train, calibration=test-train, test=n-test,
                threshold=threshold, features=FEATURES, rows=records,
                metrics=metrics(truth, alerts),
                warning="Fault labels found in the baseline or calibration period."
                if labels is not None and labels[:test].any() else "")
