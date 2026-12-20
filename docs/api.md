# Same-origin API

GET / obtains the CSRF cookie. Send X-CSRFToken with POST requests. Login rotates that cookie. Use session authentication. JSON is used except where indicated.

| Route | Purpose |
|---|---|
| POST /api/login | Form fields username and password |
| GET /api/state | Authenticated snapshot, incidents, files, history, actions, policies and role |
| WS /ws | Signed-in refresh notifications. Fetch the snapshot again on refresh. |
| POST /api/upload | Administrator multipart file, maximum 10 MiB, unique filename |
| POST /api/vault | JSON file field containing the vault filename. Returns authorized bytes or 403/429 |
| POST /api/command | JSON op and fields below |

| op | Parameters | Role |
|---|---|---|
| start, stop | None | Administrator |
| investigate, confirm, dismiss, submit | Incident id | Analyst or administrator |
| modify | Incident id, control selected from options and minutes | Analyst or administrator |
| approve, reject | Incident id, control, minutes and current limit | Administrator |
| resolve | Verified incident id | Administrator |
| restore | Action id | Administrator |
| acl | file and names array | Administrator |
| label | Exact scored sample at timestamp and unusual boolean | Administrator |
| policy | Three increasing cuts, limit, cpu percent and outbound MB/s | Administrator |
| create | name, password, role | Administrator |
| toggle | Another user's id | Administrator |
| purge | days of non-incident retention | Administrator |
| logout | None | Signed-in users |

A policy probe checks the effective gateway rule. Only actual restricted requests count as blocked. An access list denial counts separately. Invalid or stale decisions return 400. Failed verifications are recorded as Action Failed. Restoring an action leaves other policies and ACLs intact. Session revocation deletes current session records. A new login is required. Login controls expire after 1–15 minutes. A zero-minute vault rule lasts until restored.

The state endpoint limits results to 400 recent events, 300 additional older incidents, 500 action records and 500 audit rows. Reports export a snapshot. Do not use the interface as an unbounded forensic archive. The direct peer address is used for application controls. Keep the server on loopback and avoid forwarding untrusted client IP headers.
