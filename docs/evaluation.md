# Validation and model behaviour

## Live signals

The worker reads OS metadata about every three seconds plus collection time. CPU usage is measured during a quarter-second window. Throughput is the aggregate change in interface byte counters divided by elapsed monotonic time. Loopback and virtual interfaces may also be counted. The socket list is a snapshot, so short-lived connections may be missed. Where psutil lacks access, the page reports unavailable fields. A missing or partial process list must not be treated as proof that a system is safe.

CPU and outbound warning settings apply after three consecutive readings. The first 60 usable intervals build a CPU-based scikit-learn reconstruction model on log-transformed CPU usage, memory usage, process count, inbound rate and outbound rate. The first 48 are treated as a provisional normal baseline and 12 calibrate the 98th percentile MSE with a 0.25 floor. Start during ordinary activity. A compromised or unusually busy baseline can bias detection.

Three consecutive excessive reconstruction errors produce a review signal. Once administrators label five normal observations, the threshold blends 80% of its initial value with 20% of the normal reviewed error quantile bounded between half and double the initial threshold. The optional 60-tree balanced Random Forest uses the five inputs and reconstruction error. It requires ten normal and ten unusual labels among the most recent 2,000 reviewed examples. At least three consecutive unusual votes at or above 85% can also trigger review. Votes are not calibrated attack probabilities.

The forest reserves a stratified 25% holdout for diagnostic metrics, then refits on all available labels. The confusion matrix uses normal and unusual in that order. Small samples, selection bias and temporal correlation can inflate these numbers. No benchmark accuracy or malware detection guarantee is supplied. The application uses heuristic risk points to prioritize review. They are separate from measured classifier votes.

Authentication and vault monitoring remain active while the service is running. Five failed sign-ins, three ACL denials or eight allowed downloads in one minute trigger review. The detector deduplicates repeated alerts. A control probe is distinct from a real blocked request. An administrator must approve the disruptive response. The login endpoint also has a basic process-local abuse throttle independent of incident handling.

## Optional offline research

train.py accepts real labeled UNSW-NB15 and CICIDS2017 CSVs using the documented flow headers in the loader. Provide your own authorized datasets. No training runs automatically at installation. Install requirements-training.txt to run TensorFlow CPU training, or set LIGHT=1 for the scikit-learn alternative. Example commands for files with the appropriate labels are below.

```bash
python train.py UNSW_NB15_training-set.csv --holdout Worms
python train.py Monday.csv Tuesday.csv Wednesday.csv Friday.csv --holdout Bot
```

Include normal traffic and at least two attack categories. Each run overwrites detector.joblib. The offline comparison evaluates a held-out attack label and a stratified known-category test split. It is not connected to the live dashboard because packet-flow and host features have different meanings. Load trusted locally trained bundles only.

## Repeatable checks

After setup run `python manage.py test`. The 17 checks include two CSV schema checks on constructed rows, access controls, alert creation, rollback, expiry, real Django session deletion, login restrictions, counter resets, CSRF and hybrid model behaviour. Test fixtures are isolated from the running database.

For browser verification install Playwright and Chromium, then run `python browser_test.py`. This uses a temporary SQLite database, port 8092 and checks 12 screens at 390, 820 and 1440 pixels. It checks Start, rate availability, Stop and encrypted file round-trip. A separate Linux collector check used shorter sampling intervals to reach model inference past calibration. These tests do not validate Windows OS visibility, public deployment, load handling or real-world detection accuracy.

Keep .env, the database and exports private. Pruning from Settings removes older non-incident records and training labels. Delete expired Django sessions with `python manage.py clearsessions`. Keep the service local. This implementation has no production hardening assessment, OS enforcement agent or external cloud integration.
