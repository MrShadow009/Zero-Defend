"""Fit, calibrate, test and export a CPU inference bundle."""

import argparse, os, time, json

os.environ.update(
    TF_NUM_INTEROP_THREADS="1",
    TF_NUM_INTRAOP_THREADS="1",
    CUDA_VISIBLE_DEVICES="-1",
    OMP_NUM_THREADS="1",
)
from core.ml import *
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import *

rng = np.random.default_rng(42)


def data(files):
    if not files:
        raise SystemExit("Provide real labeled benchmark CSV files and --holdout.")
    frames = []
    names = set()
    for file in files:
        for df in pd.read_csv(
            file, chunksize=25000, encoding="latin1", low_memory=False
        ):
            df.columns = df.columns.str.strip().str.lower()
            if "attack_cat" in df:
                names.add("UNSW-NB15")
                cols = ["dur", "spkts", "dpkts", "sbytes", "dbytes", "attack_cat"]
                factor = 1000
            else:
                names.add("CICIDS2017")
                cols = [
                    "flow duration",
                    "total fwd packets",
                    "total backward packets",
                    "total length of fwd packets",
                    "total length of bwd packets",
                    "label",
                ]
                factor = 0.001
            d = df[cols].copy()
            d.columns = range(6)
            for i in range(5):
                d[i] = pd.to_numeric(d[i], errors="coerce")
            d[0] *= factor
            d[5] = d[5].str.strip().replace({"BENIGN": "Normal"})
            d = d.replace([np.inf, -np.inf], np.nan).dropna()
            d = d[(d.iloc[:, :5] >= 0).all(axis=1)]
            frames.append(d.sample(min(1500, len(d)), random_state=42))
    return pd.concat(frames).drop_duplicates(), "+".join(sorted(names))


def evaluate(y, s, cut):
    pred = s >= cut
    tn, fp, fn, tp = map(int, confusion_matrix(y, pred, labels=[0, 1]).ravel())
    p, r, f, _ = precision_recall_fscore_support(
        y, pred, average="binary", zero_division=0
    )
    return dict(
        accuracy=accuracy_score(y, pred),
        precision=p,
        recall=r,
        F1=f,
        AUC=roc_auc_score(y, s),
        FPR=fp / (tn + fp),
        FNR=fn / (tp + fn),
        matrix=[[tn, fp], [fn, tp]],
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv", nargs="*")
    ap.add_argument("--holdout", required=True)
    a = ap.parse_args()
    df, name = data(a.csv)
    unseen = df[5] == a.holdout
    print(df[5].value_counts(), flush=True)
    if a.holdout == "Normal" or not unseen.any():
        raise SystemExit("Select --holdout from the printed labels")
    known = df[~unseen]
    rare = known[5].value_counts().loc[lambda x: x < 8].index
    if len(rare):
        print("Excluded labels with fewer than 8 examples", list(rare))
        known = known[~known[5].isin(rare)]
    if "Normal" not in set(known[5]) or known[5].nunique() < 2:
        raise SystemExit(
            "Include benign and at least two different attack categories including holdout."
        )
    tr, test = train_test_split(
        known, test_size=0.22, stratify=known[5], random_state=42
    )
    tr, val = train_test_split(tr, test_size=0.2, stratify=tr[5], random_state=43)
    raw = lambda d: np.log1p(d.iloc[:, :5].to_numpy(float))
    scale = StandardScaler().fit(raw(tr[tr[5] == "Normal"]))
    transform = lambda d: scale.transform(raw(d))
    X = transform(tr)
    normal = X[tr[5] == "Normal"]
    history = []
    if os.getenv("LIGHT") == "1":
        from sklearn.neural_network import MLPRegressor

        net = MLPRegressor(
            hidden_layer_sizes=(8, 2, 8), max_iter=150, random_state=42
        ).fit(normal, normal)
        layers = list(zip(net.coefs_, net.intercepts_))
        history = net.loss_curve_
        backend = "sklearn"
    else:
        from tensorflow import keras

        keras.utils.set_random_seed(42)
        D = keras.layers.Dense
        net = keras.Sequential(
            [keras.Input((5,)), D(8, "relu"), D(2, "relu"), D(8, "relu"), D(5)]
        )
        net.compile(optimizer=keras.optimizers.Adam(0.005), loss="mse")
        for epoch in range(35):
            net.reset_metrics()
            for batch in np.array_split(
                rng.permutation(normal), max(1, len(normal) // 64)
            ):
                loss = net.train_on_batch(batch, batch)
            history.append(float(loss))
        layers = [l.get_weights() for l in net.layers]
        backend = "TensorFlow / Keras"
    err = lambda x: errors(x, layers)
    t = float(max(1e-6, np.quantile(err(transform(val[val[5] == "Normal"])), 0.98)))

    def forest(x):
        return RandomForestClassifier(
            n_estimators=80,
            max_depth=14,
            min_samples_leaf=3,
            class_weight="balanced_subsample",
            random_state=42,
        ).fit(x, tr[5])

    base = forest(X)
    rf = forest(np.c_[X, err(X)])

    def prob(m, x):
        return 1 - m.predict_proba(x)[:, list(m.classes_).index("Normal")]

    def risks(d):
        x = transform(d)
        e = err(x)
        return score(e, t, prob(rf, np.c_[x, e]))

    c = risks(val)
    sweep = {str(i): evaluate(val[5] != "Normal", c, i) for i in (25, 50, 75)}
    x = transform(test)
    e = err(x)
    y = test[5] != "Normal"
    metrics = {
        "Autoencoder": evaluate(y, e, t),
        "Random Forest": evaluate(y, prob(base, x), 0.5),
        "Hybrid": evaluate(y, risks(test), 50),
    }
    u = transform(df[unseen])
    ue = err(u)
    counts, bins = np.histogram(np.minimum(e / t, 6), bins=12, range=(0, 6))
    report = dict(
        dataset=name,
        backend=backend,
        version=time.strftime("%Y%m%d-%H%M%S", time.gmtime()),
        train=len(tr),
        validation=len(val),
        test=len(test),
        threshold=t,
        metrics=metrics,
        history=history,
        distribution=counts.tolist(),
        sweep=sweep,
        holdout=a.holdout,
        unseen=len(u),
        unknown={
            "Autoencoder": float((ue >= t).mean()),
            "Random Forest": float((prob(base, u) >= 0.5).mean()),
            "Hybrid": float((risks(df[unseen]) >= 50).mean()),
        },
    )
    json.dumps(report)
    joblib.dump(
        dict(layers=layers, scale=scale, rf=rf, report=report), PATH, compress=3
    )
    print(metrics)


if __name__ == "__main__":
    main()
