# ZERO DEFEND • Live host edition

**Behaviour-Based Cloud Intrusion Detection with Human-Verified Security Response**

Detect Intelligently. Respond Responsibly. Protect Proactively.

This version starts with an empty vault, no example accounts other than your own administrator, no simulated activity and no preloaded scores. The monitor reads the operating system running Django. Start it on your PC to see that PC. A browser connecting to another server would see the server.

## Windows 10/11

1. Extract the entire ZIP to a **new writable folder**. Leave your previous version untouched. Install 64-bit Python 3.12 with the Python launcher if necessary.
2. Double-click **start_windows.bat**. The first run needs internet access to install dependencies. Wait for the terminal to ask you for a password. Type your chosen password twice. The characters stay hidden.
3. Keep the terminal open and visit [ZERO DEFEND](http://127.0.0.1:8000/). Sign in as **admin** with your chosen password. Use Settings to create additional users.
4. Click **Start Monitoring**. The first system reading should appear in a few seconds. Transfer rates require two observations. Use **System Details** to view hardware, running processes and network adapters. **Live Monitoring** shows sockets, applications and remote endpoints.
5. Click **Stop Monitoring** to freeze the last snapshot. Starting again clears the in-memory chart and learns a new baseline. Closing only the browser leaves the collector running. Ctrl+C in the server terminal stops the application.

For a forgotten password, run this in PowerShell from the extracted project folder after installation.

```powershell
.\.venv\Scripts\python.exe manage.py changepassword admin
```

## Linux and manual setup

Use `bash start_linux.sh` with Python 3.12 and its venv package. For manual setup use these commands with the virtual environment active. On Windows the virtual environment interpreter is .venv\Scripts\python.exe.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python setup_live.py
python manage.py runserver 127.0.0.1:8000 --noreload
```

The compiled frontend is included. Developers can use `npm ci` and `npm run build` to regenerate dist. The backend serves the React UI and API from the same origin.

## Vercel deployment

Vercel's filesystem and function instances are not durable, so do not use the local SQLite database for a deployed instance. Configure a persistent PostgreSQL database and set these Vercel environment variables:

- `DATABASE_URL` or `POSTGRES_URL`: the PostgreSQL connection URL (include `sslmode=require` if required by the provider).
- `SECRET_KEY` and `FILE_KEY`: long-lived secret values; keep `FILE_KEY` backed up because it encrypts vault files.
- `HOSTS`: the deployed hostname, for example `zero-defend-live.vercel.app`.

After adding the variables to the Vercel project, link the project locally and run migrations and create the administrator once against the production database:

```powershell
vercel link
vercel env run -e production -- .\.venv\Scripts\python.exe manage.py migrate
vercel env run -e production -- .\.venv\Scripts\python.exe manage.py seed
```

The seed command prompts for the initial admin password. The administrator and data in a local `live.sqlite3` are not copied to the deployed database.

## Check it with real activity

- Open a browser or another application on the same machine. Check its process name, CPU, network rate and sockets. Availability depends on OS permissions. A dash means missing data. A zero can be an actual measurement. Throughput includes all visible interfaces and the console's own traffic.
- In **Data Protection**, upload a non-sensitive test file under 10 MiB. Download it to verify the contents. This creates an encrypted vault copy. The original and downloaded copies remain outside the vault.
- In Settings create a Viewer account. Sign in with it in a private browser window. Requests for the private file should be denied. Three unauthorized requests in one minute create an incident. In the admin window open the incident, choose Investigate and Request approval. Review the account and approve a temporary suspension of vault access. Grant that user file permission in Data Protection. The approved suspension still denies download. Restore access in Prevention History and repeat the request. Confirm it now succeeds.
- **AI Analytics** starts without a model accuracy figure. Keep monitoring during normal use for at least 60 valid network intervals, usually 3–4 minutes. The autoencoder then scores new observations. The forest trains when an administrator has reviewed at least ten normal and ten unusual scored observations. Only label observations you can verify. Do not manufacture labels to fill a chart.

## Boundaries

The monitor observes the host. It does not interrupt arbitrary system downloads, terminate programs, isolate the PC, inspect packet contents, install firewall rules or administer a cloud account. Aggregate traffic alone cannot prove malware or identify which process sent particular bytes. Host alerts support investigation and closure. Disruptive actions apply to ZERO DEFEND logins, sessions and vault access after approval. A blocked peer IP can cover multiple users, especially on localhost. Stopping host sampling leaves application authentication, vault policies and auditing in place.

The administrator, analyst and viewer can see host details and security metadata. Only give accounts to trusted people. Snapshots can include IP addresses, process names and file names. Protect exported reports. The service stores files in live.sqlite3 with a separate Fernet key in .env. Back up both securely. Losing the key makes copies unreadable. Do not reuse the old lab database, commit secrets or expose this local server publicly. The single-process collector and WebSocket layer require one server process. Reviewed labels and incident history persist between launches.

[Architecture and diagrams](docs/architecture.md) · [API](docs/api.md) · [Tests, models and limitations](docs/evaluation.md)
