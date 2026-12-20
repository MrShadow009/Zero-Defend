"""A single sampling thread for the local, single-worker ASGI deployment."""

import logging, platform, socket, threading, time, os, sys, shutil
from collections import deque
from pathlib import Path
import psutil as ps
import numpy as np
from django.db import close_old_connections, connections
from .engine import *

INTERVAL = 3


def machine():
    cpu = platform.processor() or platform.machine()
    if sys.platform.startswith("linux"):
        try:
            cpu = next(
                line.split(":", 1)[1].strip()
                for line in Path("/proc/cpuinfo").read_text().splitlines()
                if line.startswith("model name")
            )
        except (OSError, StopIteration):
            pass
    return dict(
        host=socket.gethostname(),
        os=platform.platform(),
        cpu=cpu,
        arch=platform.machine(),
        physical=ps.cpu_count(False),
        logical=ps.cpu_count(),
        boot=ps.boot_time() * 1000,
        ram=ps.virtual_memory().total,
    )


def endpoint(addr):
    if not addr:
        return "—"
    return f"[{addr.ip}]:{addr.port}" if ":" in addr.ip else f"{addr.ip}:{addr.port}"


def observe():
    errors = []

    def attempt(fn, key, default=None):
        try:
            return fn()
        except (ps.Error, OSError, NotImplementedError, RuntimeError):
            errors.append(key)
            return default

    mem = ps.virtual_memory()
    disk = attempt(lambda: ps.disk_usage(Path.home().anchor), "Disk")
    net = attempt(lambda: ps.net_io_counters(pernic=True), "Network")
    stats = attempt(ps.net_if_stats, "Link status", {})
    ips = attempt(ps.net_if_addrs, "Interface addresses", {})
    adapters = [
        dict(
            name=n,
            address=", ".join(
                a.address
                for a in ips.get(n, [])
                if a.family in (socket.AF_INET, socket.AF_INET6)
            ),
            state=("Up" if stats[n].isup else "Down") if n in stats else "Unknown",
            rx=v.bytes_recv,
            tx=v.bytes_sent,
        )
        for n, v in (net or {}).items()
    ]
    processes = {}
    for proc in ps.process_iter(["pid", "name", "memory_info", "status"]):
        m = proc.info
        processes[proc.pid] = dict(
            pid=proc.pid,
            name=m["name"] or "Unavailable",
            rss=m["memory_info"].rss if m["memory_info"] else None,
            status=m["status"],
        )
    sockets = attempt(lambda: ps.net_connections(kind="inet"), "Socket details")
    rows = [
        dict(
            source=endpoint(s.laddr),
            destination=endpoint(s.raddr),
            protocol="TCP" if s.type == socket.SOCK_STREAM else "UDP",
            status=s.status,
            pid=s.pid,
            process=processes.get(s.pid, {}).get("name", "Unavailable"),
        )
        for s in sockets or []
    ]
    rows.sort(key=lambda r: r["status"] != "ESTABLISHED")
    try:
        battery = ps.sensors_battery()
    except (AttributeError, ps.Error, OSError):
        battery = None
    return (
        dict(
            at=now().isoformat(),
            cpu=ps.cpu_percent(),
            memory=mem.percent,
            available=mem.available,
            disk=disk.percent if disk else None,
            free=disk.free if disk else None,
            total=disk.total if disk else None,
            count=len(processes),
            established=(
                sum(s["status"] == "ESTABLISHED" for s in rows)
                if sockets is not None
                else None
            ),
            battery=round(battery.percent) if battery else None,
        ),
        dict(
            adapters=adapters,
            processes=sorted(
                processes.values(), key=lambda x: x["rss"] or 0, reverse=True
            ),
            sockets=rows,
            errors=errors,
        ),
        net,
    )


def rates(prev, current, elapsed):
    if prev is None or current is None or elapsed <= 0:
        return None, None
    common = prev.keys() & current.keys()
    if not common:
        return None, None
    return tuple(
        round(
            sum(
                max(0, getattr(current[k], attr) - getattr(prev[k], attr))
                for k in common
            )
            / elapsed,
            1,
        )
        for attr in ("bytes_recv", "bytes_sent")
    )


def vector(s):
    return [s[k] for k in ["cpu", "memory", "count", "rx", "tx"]]


class Baseline:
    def __init__(self):
        self.rows = []
        self.model = None
        self.threshold = None
        self.forest = None
        self.version = None
        self.counts = [0, 0]
        self.report = None

    def train_forest(self):
        latest = (
            ReviewedSample.objects.order_by("-at").values_list("at", flat=True).first()
        )
        if self.version == latest:
            return
        if latest is None:
            self.forest = None
            self.report = None
            self.version = None
            self.counts = [0, 0]
            self.threshold = self.initial
            return
        from sklearn.ensemble import RandomForestClassifier
        from sklearn.metrics import (
            accuracy_score,
            precision_score,
            recall_score,
            f1_score,
            roc_auc_score,
            confusion_matrix,
        )
        from sklearn.model_selection import train_test_split

        labels = list(ReviewedSample.objects.order_by("-id")[:2000])
        y = np.array([r.unusual for r in labels], int)
        self.counts = [int((y == k).sum()) for k in (0, 1)]
        self.version = latest
        self.forest = None
        self.report = None

        x = np.log1p([r.vector for r in labels])
        z = (x - self.mean) / self.std
        err = np.square(z - self.model.predict(z)).mean(1)
        if self.counts[0] >= 5:
            self.threshold = float(
                0.8 * self.initial
                + 0.2
                * np.clip(
                    np.quantile(err[y == 0], 0.98), self.initial * 0.5, self.initial * 2
                )
            )
        if min(self.counts) < 10:
            return
        x = np.c_[x, err]
        X, T, Y, H = train_test_split(x, y, test_size=0.25, stratify=y, random_state=42)
        rf = RandomForestClassifier(
            n_estimators=60, max_depth=8, class_weight="balanced", random_state=42
        )
        rf.fit(X, Y)
        prob = rf.predict_proba(T)[:, 1]
        pred = prob >= 0.5
        self.report = dict(
            accuracy=accuracy_score(H, pred),
            precision=precision_score(H, pred, zero_division=0),
            recall=recall_score(H, pred, zero_division=0),
            F1=f1_score(H, pred, zero_division=0),
            AUC=roc_auc_score(H, prob),
            matrix=confusion_matrix(H, pred).tolist(),
            test=len(H),
        )
        self.forest = rf.fit(x, y)

    def update(self, s):
        if s["rx"] == None:
            return
        x = np.log1p(vector(s))
        if self.model is None:
            self.rows.append(x)
            if len(self.rows) < 60:
                return
            from sklearn.neural_network import MLPRegressor

            data = np.array(self.rows)
            self.mean = data[:48].mean(0)
            self.std = np.maximum(data[:48].std(0), [0.15, 0.03, 0.02, 0.5, 0.5])
            z = (data - self.mean) / self.std
            self.model = MLPRegressor(
                hidden_layer_sizes=(6, 2, 6),
                random_state=42,
                max_iter=400,
                learning_rate_init=0.01,
            ).fit(z[:48], z[:48])
            self.initial = self.threshold = float(
                max(
                    0.25,
                    np.quantile(
                        np.square(z[48:] - self.model.predict(z[48:])).mean(1), 0.98
                    ),
                )
            )
            return
        t0 = time.perf_counter()
        z = (x - self.mean) / self.std
        s["mse"] = float(np.mean((z - self.model.predict([z])[0]) ** 2))
        self.train_forest()
        s["threshold"] = self.threshold
        if self.forest is not None:
            s["vote"] = round(
                100 * float(self.forest.predict_proba([np.r_[x, s["mse"]]])[0, 1]), 1
            )
        s["ms"] = round((time.perf_counter() - t0) * 1000, 3)


def alert(sample, history, hostname):
    if len(history) < 3:
        return
    with transaction.atomic():
        p = policy()
        tests = [
            ("Sustained CPU load", "cpu", p.cpu, "%", 45),
            ("Elevated outbound traffic", "tx", p.outbound * 1e6, " B/s", 62),
        ]
        for category, key, limit, unit, risk in tests:
            if all(x.get(key) is not None and x[key] >= limit for x in history[-3:]):
                evidence = f"Three consecutive samples above {limit:g}{unit}. Latest {sample[key]:,.1f}{unit}."
                break
        else:
            if all(x.get("vote", 0) >= 85 for x in history[-3:]):
                risk = 65
                category = "Unusual host behaviour"
                evidence = f"Three high forest votes. Latest {sample['vote']}% for unusual behaviour."
            elif not all(
                x.get("mse", 0) > x.get("threshold", float("inf")) for x in history[-3:]
            ):
                return
            else:
                risk = 52
                category = "Behavioural anomaly"
                evidence = f"Three reconstruction errors above baseline. Latest {sample['mse']:.3f} vs {sample['threshold']:.3f}."
        if Incident.objects.filter(
            category=category,
            event__source=hostname,
            event__at__gt=now() - timedelta(minutes=5),
        ).exists():
            return
        e = Event.objects.create(
            origin="Host",
            source=hostname,
            user="—",
            resource="System",
            kind="Observation",
            status="Review",
            evidence=evidence + " This signal alone does not establish an attack.",
            features=sample,
        )
        detect(e, p, category, risk, inspect)


class Monitor:
    def __init__(self):
        self.guard = threading.Lock()
        self.lifecycle = threading.Lock()
        self.worker = None
        self.reset()

    def reset(self):
        self.samples = deque(maxlen=300)
        self.info = {}
        self.detail = {}
        self.message = ""
        self.started = None
        self.running = False
        self.learned = 0
        self.threshold = None
        self.report = None
        self.counts = [0, 0]

    def start(self):
        with self.lifecycle:
            require(
                not self.worker or not self.worker.is_alive(), "Monitor already running"
            )
            with self.guard:
                self.reset()
                self.running = True
                self.started = now()
                self.cancel = threading.Event()
                self.worker = threading.Thread(
                    target=self.run, daemon=True, name="Zero Defend sampler"
                )
                self.worker.start()

    def stop(self):
        with self.lifecycle:
            require(self.running, "Monitor is already stopped")
            self.cancel.set()
            self.worker.join(20)
            require(not self.worker.is_alive(), "Finishing current OS request")

    def snapshot(self):
        with self.guard:
            return dict(
                running=self.running,
                started=self.started,
                info=self.info,
                detail=self.detail,
                samples=list(self.samples),
                error=self.message,
                learned=self.learned,
                threshold=self.threshold,
                report=self.report,
                counts=self.counts,
            )

    def run(self):
        try:
            info = machine()
            baseline = Baseline()
            prev = None
            last = None
            ps.cpu_percent()
            while not self.cancel.is_set():
                close_old_connections()
                cpu = ps.cpu_percent(interval=0.25)
                s, detail, counters = observe()
                s["cpu"] = cpu
                t = time.monotonic()
                s["rx"], s["tx"] = rates(prev, counters, t - last if last else 0)
                last = t
                prev = counters
                try:
                    baseline.update(s)
                except Exception as ex:
                    logging.exception("Model update failed")
                    self.message = (
                        "Model unavailable. OS monitoring continues. "
                        + type(ex).__name__
                    )
                    baseline = Baseline()
                if self.cancel.is_set():
                    break
                with self.guard:
                    self.info = info
                    self.detail = detail
                    self.samples.append(s)
                    self.learned = len(baseline.rows)
                    self.threshold = baseline.threshold
                    self.report = baseline.report
                    self.counts = baseline.counts
                alert(s, list(self.samples)[-3:], info["host"])
                ping()
                if self.cancel.wait(INTERVAL):
                    break
        except Exception as ex:
            logging.exception("Sampling failed")
            self.message = (
                f"Sampling stopped ({type(ex).__name__}). Check terminal for details."
            )
        finally:
            connections.close_all()
            with self.guard:
                self.running = False
            ping()


monitor = Monitor()
