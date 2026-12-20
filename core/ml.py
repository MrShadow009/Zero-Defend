"""Portable inference. Only load trusted, locally produced model bundles."""

from pathlib import Path
from functools import lru_cache
from time import perf_counter
import numpy as np, joblib

PATH = Path(__file__).resolve().parents[1] / "detector.joblib"


@lru_cache
def bundle():
    return joblib.load(PATH)


def errors(X, layers):
    y = X
    for i, (w, b) in enumerate(layers):
        y = y @ w + b
        if i < len(layers) - 1:
            y = np.maximum(0, y)
    return np.square(y - X).mean(axis=1)


def score(err, t, p):
    return np.minimum(100, np.rint(45 * np.minimum(err / (2 * t), 1) + 55 * p)).astype(
        int
    )


def infer(rows, threshold=None):
    start = perf_counter()
    b = bundle()
    X = b["scale"].transform(np.log1p(rows))
    e = errors(X, b["layers"])
    rf = b["rf"]
    probs = rf.predict_proba(np.c_[X, e])
    t = threshold or b["report"]["threshold"]
    risks = score(e, t, 1 - probs[:, list(rf.classes_).index("Normal")])
    latency = (perf_counter() - start) * 1000 / len(rows)
    return [
        dict(
            error=float(a),
            threshold=t,
            prediction=str(rf.classes_[p.argmax()]),
            confidence=round(100 * float(p.max()), 1),
            risk=int(r),
            ms=round(latency, 4),
        )
        for a, p, r in zip(e, probs, risks)
    ]
