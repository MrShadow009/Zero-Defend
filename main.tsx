import React, { useEffect as effect, useState as state, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  LayoutDashboard,
  Activity,
  Radar,
  ShieldAlert,
  ScanLine,
  LockKeyhole,
  Cloud,
  History,
  BrainCircuit,
  FileChartColumn,
  ScrollText,
  Settings,
  PanelLeft,
  Search,
  Bell,
  Sun,
  Moon,
  LogOut,
  Play,
  Pause,
  Download,
  ArrowUpRight,
  ChevronRight,
  ShieldCheck,
  TriangleAlert,
  Globe,
  Clock,
  Radio,
  Database,
  Server,
  ChevronDown,
  X,
  Check,
  Network,
  OctagonAlert,
  Filter,
  RefreshCw,
  Menu,
  FlaskConical,
  UserRound,
  KeyRound,
  Shield,
  ArrowRight,
  CircleDot,
} from "lucide-react";
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  PieChart,
  Pie,
  Cell,
  BarChart,
  Bar,
} from "recharts";
import { motion } from "framer-motion";
import "@fontsource-variable/inter/index.css";
import "./style.css";
type Row = Record<string, any>;
const nav = [
  "Overview",
  "Live Monitoring",
  "Signal Analysis",
  "Security Incidents",
  "Response Center",
  "Data Protection",
  "System Details",
  "Prevention History",
  "AI Analytics",
  "Security Reports",
  "Audit Logs",
  "Settings",
];
const icons = [
  LayoutDashboard,
  Activity,
  Radar,
  ShieldAlert,
  ScanLine,
  LockKeyhole,
  Cloud,
  History,
  BrainCircuit,
  FileChartColumn,
  ScrollText,
  Settings,
];
const bands = ["Critical", "High", "Medium", "Low"],
  colors = ["#ff6179", "#ffab51", "#4a91ff", "#32d3b0", "#9c8aff", "#38ccfa"];
const time = (a: any) => new Date(a).toLocaleTimeString("en-GB"),
  date = (a: any) => new Date(a).toLocaleString(),
  pct = (n: number) => (n * 100).toFixed(2) + "%",
  bytes = (n: number) =>
    n >= 1e6 ? (n / 1e6).toFixed(2) + " MB" : (n / 1000).toFixed(1) + " KB";
const matches = (e: Row, q: string) =>
  Object.values(e)
    .join(" ")
    .toLowerCase()
    .includes(q.trim().replace(/^ZD-/i, "").toLowerCase());
function save(name: string, blob: Blob) {
  let a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}
const exportRows = (rows: any, name = "events") =>
  save(
    name + ".json",
    new Blob([JSON.stringify(rows, null, 2)], { type: "application/json" }),
  );
async function api(path: string, data?: any) {
  let res = await fetch(
    "/api/" + path,
    data
      ? {
          method: "POST",
          headers: {
            "X-CSRFToken":
              document.cookie.match(/csrftoken=([^;]+)/)?.[1] || "",
            ...(path === "login" || path === "upload"
              ? {}
              : { "Content-Type": "application/json" }),
          },
          body:
            path === "login" || path === "upload" ? data : JSON.stringify(data),
        }
      : {},
  );
  if (res.ok && path === "vault") return res.blob();
  let v = await res
    .json()
    .catch(() => ({ detail: "Server error. Refresh and try again." }));
  if (!res.ok) throw Error(v.detail || v[0] || "Request failed");
  return v;
}
function Logo() {
  return (
    <div className="logo">
      <svg width="34" height="39" viewBox="0 0 38 42" fill="none">
        <path
          d="M19 2 35 8v12Q34 32 19 40 4 32 3 20V8Z"
          stroke="#3dd5ff"
          strokeWidth="2.5"
        />
        <path d="M10 12H28L15 26H26L22 30H7L20 16H10Z" fill="#518cff" />
      </svg>
      <span>
        ZERO <b>DEFEND</b>
      </span>
    </div>
  );
}
function Login({ done, error }) {
  return (
    <main className="login">
      <div className="art">
        <Logo />
        <div className="orbit">
          <ShieldCheck size={116} strokeWidth={1} />
        </div>
        <h1>
          Detect intelligently.
          <br />
          Respond responsibly.
          <br />
          <b>Protect proactively.</b>
        </h1>
        <p>
          Behaviour-Based Cloud Intrusion Detection with Human-Verified Security
          Response
        </p>
      </div>
      <form
        onSubmit={async (e) => {
          e.preventDefault();
          try {
            await api(
              "login",
              new URLSearchParams(new FormData(e.currentTarget) as any),
            );
            done();
          } catch (x) {
            error(x.message);
          }
        }}
      >
        <Logo />
        <div className="label">SECURITY OPERATIONS</div>
        <h1>Welcome back</h1>
        <p>Sign in to your security workspace.</p>
        <label>
          Username
          <input required name="username" autoComplete="username" />
        </label>
        <label>
          Password
          <input
            required
            type="password"
            name="password"
            autoComplete="current-password"
          />
        </label>
        <button className="primary">
          Sign in <ArrowRight />
        </button>
        <small>
          <LockKeyhole /> Authorized access only
        </small>
      </form>
    </main>
  );
}
function Pill({ e }) {
  return (
    <span className="pill" style={{ color: colors[bands.indexOf(e.severity)] }}>
      <CircleDot />
      {e.severity}
    </span>
  );
}
function Select({ list, value, on, label = "Select" }) {
  return (
    <select
      aria-label={label}
      value={value}
      onChange={(e) => on(e.target.value)}
    >
      {list.map((s) => (
        <option key={s}>{s}</option>
      ))}
    </select>
  );
}
function Card({ title, extra = null, children, className = "" }: any) {
  return (
    <section className={"card " + className}>
      <div className="row heading">
        <h3>{title}</h3>
        {extra}
      </div>
      {children}
    </section>
  );
}
function Empty() {
  return <p className="empty">No matching records</p>;
}
function Table({ rows, cols, click = null, size = 9, compact = false }: any) {
  const [q, Q] = state(""),
    [sort, S] = state(""),
    [asc, A] = state(true),
    [page, P] = state(0);
  let all = rows.filter((e) => matches(e, q));
  if (sort)
    all.sort(
      (a, b) =>
        (asc ? 1 : -1) *
        String(a[sort]).localeCompare(String(b[sort]), undefined, {
          numeric: true,
        }),
    );
  let n = Math.min(page, Math.max(0, Math.ceil(all.length / size) - 1));
  return (
    <>
      {!compact && (
        <div className="tools">
          <input
            placeholder="Search records…"
            value={q}
            onChange={(e) => {
              Q(e.target.value);
              P(0);
            }}
          />
          <button onClick={() => exportRows(all)}>
            <Download /> Export
          </button>
        </div>
      )}
      <div className="scroll">
        <table>
          <thead>
            <tr>
              {cols.map(([key, title]) => (
                <th key={key}>
                  <button
                    onClick={() => {
                      S(key);
                      A(!asc);
                    }}
                  >
                    {title} {sort === key ? (asc ? "↑" : "↓") : ""}
                  </button>
                </th>
              ))}
              {click && <th />}
            </tr>
          </thead>
          <tbody>
            {all.slice(n * size, n * size + size).map((e, i) => (
              <tr
                key={e.id || i}
                tabIndex={click ? 0 : undefined}
                onKeyDown={(ev) => ev.key === "Enter" && click?.(e)}
                onClick={() => click?.(e)}
              >
                {cols.map(([k, t, f]) => (
                  <td key={k}>{f ? f(e) : String(e[k] ?? "—")}</td>
                ))}
                {click && (
                  <td>
                    <ChevronRight />
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {!all.length ? (
        <Empty />
      ) : (
        !compact && (
          <div className="tools end">
            <small>
              {n * size + 1}–{Math.min(all.length, (n + 1) * size)} of{" "}
              {all.length}
            </small>
            <button disabled={!n} onClick={() => P(n - 1)}>
              Previous
            </button>
            <button
              disabled={(n + 1) * size >= all.length}
              onClick={() => P(n + 1)}
            >
              Next
            </button>
          </div>
        )
      )}
    </>
  );
}
const sev = ["severity", "Severity", (e) => <Pill e={e} />],
  stamp = ["at", "Time", (e) => <span title={date(e.at)}>{time(e.at)}</span>],
  incident = ["incident", "Incident", (e) => <b>ZD-{e.incident}</b>],
  src = ["source", "Source"],
  cat = ["category", "Threat"],
  res = ["resource", "Resource"],
  risk = ["risk", "Risk"],
  status = ["status", "Status"];
const incidentCols = [
  incident,
  cat,
  sev,
  src,
  risk,
  ["state", "Response"],
  stamp,
];
const tip = (
  <Tooltip
    contentStyle={{
      background: "#101c32",
      border: "1px solid #344865",
      borderRadius: 10,
      color: "#fff",
    }}
    itemStyle={{ color: "#d6e7ff" }}
  />
);
function Plot({ data, keys, height = 228, bar = false }: any) {
  const C = bar ? BarChart : AreaChart;
  return (
    <ResponsiveContainer width="100%" height={height}>
      <C data={data} margin={{ top: 12, right: 14, left: -14, bottom: 2 }}>
        <defs>
          {keys.map((k, i) => (
            <linearGradient id={"g" + k} x1="0" x2="0" y1="0" y2="1" key={k}>
              <stop
                offset="0"
                stopColor={i ? "#27dbce" : "#398aff"}
                stopOpacity=".45"
              />
              <stop offset="1" stopColor="#398aff" stopOpacity=".01" />
            </linearGradient>
          ))}
        </defs>
        <CartesianGrid
          vertical={false}
          stroke="var(--line)"
          strokeDasharray="4 5"
        />
        <XAxis
          dataKey="name"
          minTickGap={28}
          tickMargin={10}
          axisLine={false}
          tickLine={false}
        />
        <YAxis
          scale={keys[0] === "Inbound" ? "sqrt" : "auto"}
          tickLine={false}
          axisLine={false}
        />
        {tip}
        {keys.map((k, i) =>
          bar ? (
            <Bar
              key={k}
              dataKey={k}
              fill={i ? "#27dbce" : "#478cff"}
              radius={[4, 4, 0, 0]}
            />
          ) : (
            <Area
              key={k}
              type="monotone"
              dataKey={k}
              strokeWidth={2.3}
              stroke={i ? "#27dbce" : "#488dff"}
              fill={"url(#g" + k + ")"}
              isAnimationActive={false}
            />
          ),
        )}
      </C>
    </ResponsiveContainer>
  );
}
function Response({ e, d, cmd, admin, write, ask }: any) {
  const [ctrl, C] = state(e.control),
    [minutes, M] = state(e.minutes);
  const run = (op, extra = {}) =>
    cmd(op, {
      id: e.incident,
      control: e.control,
      minutes: e.minutes,
      ...extra,
    });
  const logs = d.logs.filter((l) => l.incident_id === e.incident).reverse();
  const act = d.actions.find((a) => a.approval__incident_id === e.incident);
  const pending = e.state === "Awaiting Approval";
  return (
    <>
      <Card title={"ZD-" + e.incident} extra={<Pill e={e} />}>
        <h2>{e.category}</h2>
        <p>
          {date(e.at)} · {e.origin}
        </p>
        {e.confirmed && (
          <strong className="green">Human-confirmed threat</strong>
        )}
        <div className="notice">{e.evidence}</div>
        <dl>
          {Object.entries({
            Status: e.state,
            Risk: e.risk + "/100",
            Source: e.source,
            Account: e.user,
            Resource: e.resource,
            ...e.features,
          }).map(([k, v]) => (
            <div key={k}>
              <dt>{k}</dt>
              <dd>{String(v)}</dd>
            </div>
          ))}
        </dl>
        <h3>Incident timeline</h3>
        {logs.map((l) => (
          <p className="timeline" key={l.id}>
            {time(l.at)} · {l.operator}
            <br />
            {l.detail}
          </p>
        ))}
      </Card>
      <Card title="Recommended response">
        <h2 className="blue">{e.control}</h2>
        <p>{e.reason}</p>
        <strong>{e.target}</strong>
        <p>
          {d.controls[e.control]}.{" "}
          {e.origin !== "Host"
            ? "Legitimate users in scope may lose access."
            : ""}
        </p>
        <p>
          {e.origin === "Host"
            ? "Review only"
            : e.control === "Revoke sessions"
              ? "Immediate sign-out. Users may sign in again."
              : (e.minutes ? e.minutes + " minutes" : "Permanent") +
                " · Restore access here or in History."}
        </p>
        <div className="stack">
          {write && (
            <>
              {["Detected", "Action Failed"].includes(e.state) && (
                <button className="primary" onClick={() => run("investigate")}>
                  Investigate
                </button>
              )}
              {e.origin !== "Host" &&
                (pending || e.state === "Under Investigation") && (
                  <details>
                    <summary>Modify action</summary>
                    <Select list={e.options} value={ctrl} on={C} />
                    {ctrl !== "Revoke sessions" && (
                      <label>
                        Minutes · 0 for permanent
                        <input
                          type="number"
                          min="0"
                          max="43200"
                          value={minutes}
                          onChange={(v) => M(+v.target.value)}
                        />
                      </label>
                    )}
                    <button
                      onClick={() => run("modify", { control: ctrl, minutes })}
                    >
                      Save proposal
                    </button>
                  </details>
                )}
              {e.state === "Under Investigation" && (
                <>
                  <button
                    onClick={() =>
                      ask(
                        "Confirm this threat based on your investigation?",
                        () => run("confirm"),
                      )
                    }
                  >
                    Confirm threat
                  </button>
                  <button
                    onClick={() =>
                      ask(
                        "Close after review without applying restrictions?",
                        () => run("dismiss"),
                      )
                    }
                  >
                    Close after review
                  </button>
                  {e.origin !== "Host" && (
                    <button className="primary" onClick={() => run("submit")}>
                      Request approval
                    </button>
                  )}
                </>
              )}
              {admin && pending && (
                <>
                  <button
                    className="primary"
                    onClick={() =>
                      ask(
                        "Execute " +
                          e.control +
                          " on " +
                          e.target +
                          "? " +
                          (e.control === "Revoke sessions"
                            ? "Irreversible for this session."
                            : e.minutes
                              ? e.minutes + " minutes"
                              : "Permanent") +
                          (e.control === "Rate limit"
                            ? " · " + d.limit + "/min"
                            : ""),
                        () => run("approve"),
                      )
                    }
                  >
                    <Check />
                    Approve and execute
                  </button>
                  <button
                    className="danger"
                    onClick={() =>
                      ask("Reject this proposal?", () => run("reject"))
                    }
                  >
                    Reject
                  </button>
                </>
              )}
              {act && (
                <>
                  <div className="notice">
                    {act.result} ·{" "}
                    {d.active.includes(act.id) ? "Active" : "Inactive"}
                  </div>
                  {admin &&
                    d.active.includes(act.id) &&
                    act.scope !== "Revoke sessions" && (
                      <button
                        onClick={() =>
                          ask("Remove this restriction?", () =>
                            cmd("restore", { id: act.id }),
                          )
                        }
                      >
                        Restore access
                      </button>
                    )}
                </>
              )}
              {admin && e.state === "Verified" && (
                <button onClick={() => run("resolve")}>Resolve incident</button>
              )}
            </>
          )}
        </div>
      </Card>
    </>
  );
}
function Config({ d, admin, ask, cmd }) {
  const [cuts, C] = state(d.cuts.join(",")),
    [limit, L] = state(d.limit),
    [days, D] = state(30),
    [cpu, Cpu] = state(d.cpu),
    [outbound, Out] = state(d.outbound);
  return (
    <div className="two">
      <Card title="Detection and prevention">
        <label>
          CPU warning (%)
          <input
            type="number"
            disabled={!admin}
            value={cpu}
            onChange={(e) => Cpu(+e.target.value)}
          />
        </label>
        <label>
          Outbound warning (MB/s)
          <input
            type="number"
            step="0.1"
            disabled={!admin}
            value={outbound}
            onChange={(e) => Out(+e.target.value)}
          />
        </label>
        <small>Warnings trigger after three consecutive observations.</small>
        <p>
          Lower bounds for Medium, High and Critical. Changes affect new events.
        </p>
        <input
          disabled={!admin}
          value={cuts}
          onChange={(e) => C(e.target.value)}
        />
        <label>
          Gateway requests per minute per IP
          <input
            disabled={!admin}
            type="number"
            value={limit}
            onChange={(e) => L(+e.target.value)}
          />
        </label>
        {admin && (
          <>
            <button
              onClick={() =>
                ask("Apply settings for future events and controls?", () =>
                  cmd("policy", {
                    cuts: cuts.split(",").map(Number),
                    limit,
                    cpu,
                    outbound,
                  }),
                )
              }
            >
              Save policy
            </button>
            <hr />
            <label>
              Keep non-incident records for this many days
              <input
                type="number"
                value={days}
                onChange={(e) => D(+e.target.value)}
              />
            </label>
            <button
              onClick={() =>
                ask("Permanently prune older non-incident records?", () =>
                  cmd("purge", { days }),
                )
              }
            >
              Prune now
            </button>
          </>
        )}
      </Card>
      <Card title="Console access">
        {admin ? (
          <>
            {d.users.map((x) => (
              <div className="row line" key={x.id}>
                {x.name} · {x.role}
                {x.name !== d.username && (
                  <button
                    onClick={() =>
                      ask("Change access for " + x.name + "?", () =>
                        cmd("toggle", { id: x.id }),
                      )
                    }
                  >
                    {x.enabled ? "Disable" : "Enable"}
                  </button>
                )}
              </div>
            ))}
            <form
              className="stack"
              onSubmit={(e) => {
                e.preventDefault();
                const f = e.currentTarget;
                let v = Object.fromEntries(new FormData(f));
                ask("Create " + v.role + " account?", () => {
                  cmd("create", v);
                  f.reset();
                });
              }}
            >
              <input name="name" placeholder="Username" required />
              <input
                type="password"
                name="password"
                placeholder="New password"
                required
                autoComplete="new-password"
              />
              <select name="role">
                <option>Viewer</option>
                <option>Security Analyst</option>
                <option>Administrator</option>
              </select>
              <button>Create account</button>
            </form>
          </>
        ) : (
          <p>
            {d.username} · {d.role}
          </p>
        )}
      </Card>
    </div>
  );
}

function Vault({ d, ask, cmd, admin, refresh, toast }: any) {
  const [file, F] = state(""),
    r = d.files.find((f) => f.name === file) || d.files[0];
  async function upload(e) {
    e.preventDefault();
    const form = e.currentTarget;
    try {
      let res = await api("upload", new FormData(form));
      form.reset();
      toast(res.message);
      refresh();
    } catch (e) {
      toast(e.message);
    }
  }
  async function download() {
    try {
      save(r.name, await api("vault", { file: r.name }));
      toast("Download authorized");
    } catch (e) {
      toast(e.message);
    }
    refresh();
  }
  return (
    <>
      <div className="two">
        <Card title="Encrypted vault">
          <p>
            Only uploaded copies are protected. Original files on your disk
            remain unchanged.
          </p>
          {admin && (
            <form onSubmit={upload} className="tools">
              <input name="file" type="file" required />
              <button className="primary">Encrypt and store</button>
              <small>10 MiB maximum · New files are private to you.</small>
            </form>
          )}
          {r ? (
            <>
              <Select list={d.files.map((f) => f.name)} value={r.name} on={F} />
              <p>
                {bytes(r.size)} · {date(r.at)} ·{" "}
                {r.allowed ? "On access list" : "Access not granted"}
              </p>
              <button onClick={download}>
                <Download />
                Request download
              </button>
            </>
          ) : (
            <Empty />
          )}
        </Card>
        <Card title="File access">
          {r && admin ? (
            d.users.map((x) => (
              <label className="line row" key={x.id}>
                {x.name}
                <input
                  type="checkbox"
                  checked={r.authorized.includes(x.name)}
                  onChange={(ev) => {
                    let names = ev.target.checked
                      ? [...r.authorized, x.name]
                      : r.authorized.filter((n) => n !== x.name);
                    ask("Update access for " + r.name + "?", () =>
                      cmd("acl", { file: r.name, names }),
                    );
                  }}
                />
              </label>
            ))
          ) : (
            <p>
              {r
                ? "Contact the administrator for access changes."
                : "Select a file after upload."}
            </p>
          )}
        </Card>
      </div>
      <Card title="Vault requests">
        <Table
          rows={d.events.filter((x) => x.origin === "Vault")}
          cols={[
            stamp,
            ["user", "User"],
            res,
            src,
            status,
            ["volume", "Bytes"],
            ["evidence", "Decision"],
          ]}
        />
      </Card>
    </>
  );
}
const fmt = (v, unit = "") => (v == null ? "—" : v + unit);
const gb = (v) => (v == null ? "—" : (v / 1073741824).toFixed(1) + " GiB");
const speed = (v) => (v == null ? "—" : bytes(v) + "/s");
function Host({ m, go }: any) {
  const s = m.samples.at(-1),
    h = m.info;
  if (!s)
    return (
      <section className="intro">
        <div className="pulse">
          <Activity />
        </div>
        <div>
          <h2>{m.running ? "Reading this computer…" : "Ready to monitor"}</h2>
          <p>
            Start monitoring to see the computer running ZERO DEFEND. Usage,
            processes and network connections appear here as the operating
            system reports them.
          </p>
        </div>
      </section>
    );
  return (
    <section className="device">
      <button onClick={() => go(6)}>
        <Server />
        <div>
          <strong>{h.host}</strong>
          <small>
            {h.os} · {h.arch}
          </small>
        </div>
        <ChevronRight />
      </button>
      {[
        ["CPU", fmt(s.cpu, "%"), h.logical + " logical cores", s.cpu],
        ["Memory", fmt(s.memory, "%"), gb(h.ram) + " installed", s.memory],
        ["Disk", fmt(s.disk, "%"), gb(s.free) + " free", s.disk],
        ["Network", speed(s.rx), "↑ " + speed(s.tx), null],
      ].map(([k, v, l, n]) => (
        <div key={k}>
          <small>{k}</small>
          <strong>{v}</strong>
          <small>{l}</small>
          {n != null && <progress max="100" value={n} />}
        </div>
      ))}
    </section>
  );
}
function App() {
  const [d, D] = state<any>(undefined),
    [page, P] = state(0),
    [panel, B] = state(""),
    [selected, I] = state(0),
    [q, Q] = state(""),
    [filter, F] = state("All severities"),
    [range, H] = state("All recent"),
    [paused, U] = state<any>(null),
    [msg, T] = state(""),
    [online, O] = state(false),
    [offline, Down] = state(false),
    [light, L] = state(localStorage.theme === "light"),
    [collapsed, C] = state(false),
    [mobile, M] = state(false),
    [confirm, V] = state<any>(null),
    [focus, J] = state<any>(null),
    [queue, G] = state("");
  const timer = useRef<any>(null),
    dialog = useRef<HTMLDialogElement>(null);
  function toast(s) {
    T(s);
    clearTimeout(timer.current);
    timer.current = setTimeout(() => T(""), 3600);
  }
  async function refresh() {
    try {
      let x = await api("state");
      Down(false);
      D(x);
    } catch (e) {
      if (e.message.includes("credentials") || e.message.includes("permission"))
        D(null);
      else {
        toast(e.message);
        Down(true);
        D((old) => (old === undefined ? null : old));
      }
    }
  }
  effect(() => {
    refresh();
  }, []);
  effect(() => {
    if (!d) return;
    let socket: WebSocket,
      closed = false,
      retry;
    function connect() {
      socket = new WebSocket(
        (location.protocol === "https:" ? "wss://" : "ws://") +
          location.host +
          "/ws",
      );
      socket.onopen = () => O(true);
      socket.onmessage = () => refresh();
      socket.onclose = () => {
        O(false);
        if (!closed) retry = setTimeout(connect, 4000);
      };
    }
    connect();
    let id = setInterval(refresh, 10000);
    return () => {
      closed = true;
      clearInterval(id);
      clearTimeout(retry);
      socket.close();
    };
  }, [d?.username]);
  effect(() => {
    document.documentElement.className = light ? "light" : "";
    localStorage.theme = light ? "light" : "dark";
  }, [light]);
  effect(() => {
    if (confirm) dialog.current?.showModal();
    else dialog.current?.close();
  }, [confirm]);
  effect(() => {
    const esc = (e) => {
      if (e.key === "Escape") {
        B("");
        M(false);
        Q("");
      }
    };
    window.addEventListener("keydown", esc);
    return () => window.removeEventListener("keydown", esc);
  }, []);
  const last = useRef<number | null>(null);
  effect(() => {
    const id = d?.events.find((e) => e.incident)?.incident;
    if (id && last.current !== null && id > last.current)
      toast("New incident · ZD-" + id);
    last.current = id || 0;
  }, [d]);
  const flash = msg && (
    <div role="status" className="toast">
      {msg}
    </div>
  );
  if (d === undefined)
    return <div className="skeleton animate-pulse">Loading workspace…</div>;
  if (!d)
    return (
      <>
        <Login done={refresh} error={toast} />
        {flash}
      </>
    );
  const admin = d.role === "Administrator",
    write = d.role !== "Viewer";
  function go(n, id = 0) {
    P(n);
    I(id);
    B("");
    M(false);
    Q("");
    G("");
    F("All severities");
    U(null);
    window.scrollTo(0, 0);
  }
  function ask(text, fn) {
    V({ text, fn });
  }
  async function cmd(op, params = {}, quiet = false) {
    try {
      let result = await api("command", {
        op,
        mode: d.mode,
        limit: d.limit,
        ...params,
      });
      if (!quiet) toast(result.message);
      if (op === "logout") {
        go(0);
        D(null);
        return;
      }
      await refresh();
    } catch (e) {
      toast(e.message);
      refresh();
    }
  }
  const events: Row[] = d.events,
    inc = [...events.filter((e) => e.incident), ...d.older],
    open = inc.filter(
      (e) => !["Resolved", "Rejected", "Verified"].includes(e.state),
    ),
    pending = open.filter((e) => e.state === "Awaiting Approval"),
    critical = open.filter((e) => e.severity === "Critical"),
    files = d.files;
  const queueRows = inc
    .filter(
      (e) =>
        matches(e, queue) &&
        (filter === "All severities" || e.severity === filter),
    )
    .sort(
      (a, b) =>
        Number(open.includes(b)) - Number(open.includes(a)) || b.risk - a.risk,
    );
  const current =
    queueRows.find((e) => e.incident === selected) || queueRows[0];
  const investigate = (e) => go(4, e.incident),
    view = (e) => {
      J(e);
      B("event");
    };
  const counts = bands.map((name, i) => ({
    name,
    value: inc.filter((e) => e.severity === name).length,
    color: colors[i],
  }));
  const categories = Array.from(new Set(inc.map((e) => e.category)))
    .map((name) => ({
      name,
      total: inc.filter((e) => e.category === name).length,
    }))
    .sort((a, b) => b.total - a.total);
  const severities = (
    <Select
      list={["All severities", ...bands]}
      value={filter}
      on={(v) => {
        F(v);
        I(0);
      }}
    />
  );

  const m = d.monitor,
    h = m.info,
    s = m.samples.at(-1),
    detail = m.detail,
    points = m.samples
      .map((x) => ({
        name: time(x.at),
        Inbound: x.rx == null ? null : +(x.rx / 1000).toFixed(2),
        Outbound: x.tx == null ? null : +(x.tx / 1000).toFixed(2),
        CPU: x.cpu,
        Memory: x.memory,
        MSE: x.mse,
        Threshold: x.threshold,
      }))
      .slice(-90);
  const stats = [
    ["Established TCP", s?.established ?? "—", Globe, 1],
    ["Open incidents", open.length, Radar, 3],
    ["Critical incidents", critical.length, OctagonAlert, 3],
    ["Blocked requests", d.blocked, ShieldCheck, 7],
    ["Encrypted files", files.length, LockKeyhole, 5],
    ["Pending approvals", pending.length, Clock, 4],
  ] as const;
  const common = { d, admin, cmd, write, ask, refresh, toast };
  const health = (
    <Card title="System health">
      <dl>
        {Object.entries({
          Monitor: m.running ? "Running" : "Stopped",
          WebSocket: online ? "Connected" : "Disconnected",
          "Last observation": s ? time(s.at) : "—",
          "OS visibility": detail.errors?.length
            ? "Partial"
            : s
              ? "Available"
              : "—",
          Database: offline ? "Unknown" : "Connected",
          Baseline: m.threshold ? "Ready" : m.learned + "/60 samples",
        }).map(([k, v]) => (
          <div key={k}>
            <dt>{k}</dt>
            <dd>{v}</dd>
          </div>
        ))}
      </dl>
    </Card>
  );
  const history = (
    <Card title="Enforcement history">
      <Table
        rows={d.actions}
        cols={[
          stamp,
          ["scope", "Control"],
          ["target", "Target"],
          ["approval__operator", "Operator"],
          ["result", "Verification"],
          [
            "expires",
            "Expiry",
            (a) => (a.expires ? date(a.expires) : "Permanent"),
          ],
          [
            "id",
            "State",
            (a) =>
              !d.active.includes(a.id) ? (
                a.scope === "Revoke sessions" ? (
                  "Completed"
                ) : a.restored ? (
                  "Removed"
                ) : (
                  "Expired"
                )
              ) : admin &&
                a.scope !== "Revoke session" &&
                d.mode === "Enforcement" ? (
                <button
                  onClick={() =>
                    ask("Remove this control?", () =>
                      cmd("restore", { id: a.id }),
                    )
                  }
                >
                  Restore access
                </button>
              ) : (
                "Active"
              ),
          ],
        ]}
      />
    </Card>
  );

  const chart = (
    <Card title="Network throughput">
      <div className="legend">
        <span>Inbound</span>
        <span>Outbound</span>
        <small>KB/s · All interfaces · √ scale</small>
      </div>
      {points.length > 1 ? (
        <Plot data={points} keys={["Inbound", "Outbound"]} />
      ) : (
        <p className="empty">Waiting for two network readings</p>
      )}
    </Card>
  );
  const workload = (
    <Card title="CPU and memory">
      <div className="legend">
        <span>CPU</span>
        <span>Memory</span>
        <small>Percent</small>
      </div>
      {points.length ? (
        <Plot data={points} keys={["CPU", "Memory"]} />
      ) : (
        <Empty />
      )}
    </Card>
  );
  const topology = (
    <Card title="Network interfaces">
      <Table
        rows={detail.adapters || []}
        cols={[
          ["name", "Adapter"],
          ["state", "Link"],
          ["address", "Addresses"],
          ["rx", "Received", (x) => bytes(x.rx)],
          ["tx", "Sent", (x) => bytes(x.tx)],
        ]}
      />
      <small>OS cumulative interface counters</small>
    </Card>
  );
  const anomalies = (
    <Card title="Behavioural baseline">
      <p>
        {m.learned} / 60 network intervals collected.{" "}
        {m.threshold
          ? "MSE threshold " + m.threshold.toFixed(4)
          : "The autoencoder learns from this monitoring session. Scores appear after calibration."}
      </p>
      {points.some((x) => x.MSE != null) && (
        <Plot data={points} keys={["MSE", "Threshold"]} />
      )}
    </Card>
  );
  const feed = (
    <Card
      title="Internet sockets"
      extra={
        <button onClick={() => U(paused ? null : detail.sockets || [])}>
          {paused ? <Play /> : <Pause />}
          {paused ? "Resume" : "Pause"}
        </button>
      }
    >
      <small>
        Current TCP and UDP endpoints visible to this service. Some processes
        require additional OS permissions.
      </small>
      <Table
        rows={paused || detail.sockets || []}
        cols={[
          ["process", "Application"],
          ["pid", "PID"],
          ["source", "Local"],
          ["destination", "Remote"],
          ["protocol", "Protocol"],
          status,
        ]}
      />
    </Card>
  );
  const activity = (
    <Card title="Security observations">
      <Table
        rows={events}
        click={(e) => (e.incident ? investigate(e) : view(e))}
        cols={[
          stamp,
          ["origin", "Origin"],
          src,
          ["user", "User"],
          ["kind", "Operation"],
          status,
          ["evidence", "Evidence"],
        ]}
      />
    </Card>
  );
  const recent = (
    <Card
      title="Recent incidents"
      extra={
        <button className="link" onClick={() => go(3)}>
          View all <ArrowUpRight />
        </button>
      }
    >
      <Table
        compact
        rows={inc.slice(0, 5)}
        cols={[incident, cat, sev, src, stamp]}
        click={investigate}
      />
    </Card>
  );
  const distribution = (
    <Card title="Threat severity" extra={<ShieldAlert />}>
      <div className="donut">
        <div>
          <PieChart width={175} height={190}>
            <Pie
              isAnimationActive={false}
              data={counts}
              innerRadius={62}
              outerRadius={79}
              dataKey="value"
              stroke="none"
              paddingAngle={3}
              cornerRadius={4}
              startAngle={90}
              endAngle={-270}
            >
              {counts.map((c) => (
                <Cell key={c.name} fill={c.color} />
              ))}
            </Pie>
            {tip}
          </PieChart>
          <strong>
            {inc.length}
            <small>Incidents</small>
          </strong>
        </div>
        <div>
          {counts.map((c) => (
            <div key={c.name} className="row">
              <i style={{ background: c.color }} />
              {c.name}
              <strong>{c.value}</strong>
            </div>
          ))}
        </div>
      </div>
      <small>All loaded incidents</small>
    </Card>
  );
  const attack = (
    <Card title="Observed categories">
      {!categories.length && <Empty />}
      {categories.slice(0, 7).map((c) => (
        <div className="bars" key={c.name}>
          <div className="row">
            {c.name}
            <strong>{c.total}</strong>
          </div>
          <div style={{ width: pct(c.total / categories[0].total) }} />
        </div>
      ))}
    </Card>
  );
  const timeline = (
    <Card title="Response timeline">
      {d.logs
        .filter((l) => l.incident_id)
        .slice(0, 6)
        .map((l) => (
          <button
            className="line row"
            key={l.id}
            onClick={() => go(4, l.incident_id)}
          >
            ZD-{l.incident_id} · {l.detail}
            <small>{time(l.at)}</small>
          </button>
        ))}
    </Card>
  );
  return (
    <div
      className={
        "shell " + (collapsed ? "collapsed " : "") + (mobile ? "mobile" : "")
      }
    >
      {mobile && <div className="veil" onClick={() => M(false)} />}
      <aside>
        <Logo />
        <nav>
          {nav.map((name, i) => {
            const Icon = icons[i];
            return (
              <React.Fragment key={name}>
                {[0, 5, 8, 11].includes(i) && (
                  <div className="label">
                    {
                      {
                        0: "OPERATIONS",
                        5: "PROTECTION",
                        8: "INSIGHTS",
                        11: "SYSTEM",
                      }[i]
                    }
                  </div>
                )}
                <button
                  title={name}
                  className={page === i ? "selected" : ""}
                  onClick={() => go(i)}
                >
                  <Icon />
                  <span>{name}</span>
                  {i === 4 && pending.length > 0 && <em>{pending.length}</em>}
                </button>
              </React.Fragment>
            );
          })}
        </nav>
        <button className="profile" onClick={() => B("profile")}>
          <b>{d.username.slice(0, 2).toUpperCase()}</b>
          <span>
            {d.username}
            <small>{d.role}</small>
          </span>
          <ChevronDown />
        </button>
      </aside>
      <main>
        <header>
          <button
            aria-label="Toggle menu"
            onClick={() =>
              window.innerWidth < 1000 ? M(!mobile) : C(!collapsed)
            }
          >
            <PanelLeft />
          </button>
          <div className="search">
            <Search />
            <input
              placeholder="Search incidents, IPs, files…"
              value={q}
              onChange={(e) => Q(e.target.value)}
            />
            {q && (
              <div className="results">
                {[...inc, ...events.filter((e) => !e.incident)]
                  .filter((e) => matches(e, q))
                  .slice(0, 7)
                  .map((e) => (
                    <button
                      key={e.id}
                      onClick={() => {
                        Q("");
                        e.incident ? investigate(e) : view(e);
                      }}
                    >
                      {e.category} · {e.source} · #{e.id}
                    </button>
                  ))}
                <button onClick={() => Q("")}>Close</button>
              </div>
            )}
          </div>
          <button
            className={online ? "green" : "red"}
            onClick={() => B("health")}
          >
            <Radio />
            <span>{online ? "Connected" : "Disconnected"}</span>
          </button>
          <button
            aria-label="Pending approvals"
            onClick={() => {
              go(4, pending[0]?.incident);
              G("Awaiting Approval");
            }}
          >
            <Clock />
            {pending.length}
          </button>
          <button aria-label="Notifications" onClick={() => B("notifications")}>
            <Bell />
          </button>
          <button aria-label="Toggle theme" onClick={() => L(!light)}>
            {light ? <Moon /> : <Sun />}
          </button>
        </header>
        <motion.div
          className="body"
          key={page}
          initial={{ opacity: 0, y: 4 }}
          animate={{ opacity: 1, y: 0 }}
        >
          <div className="row title">
            <div>
              <h1>{page === 0 ? "Security overview" : nav[page]}</h1>

              <p>
                {offline
                  ? "Connection lost · Last snapshot"
                  : m.running
                    ? "Monitoring active"
                    : s
                      ? "Stopped · Last snapshot"
                      : "Monitoring off"}{" "}
                {s ? " · " + date(s.at) : ""}
              </p>
            </div>
            {admin && (
              <button
                className={m.running ? "danger" : "primary"}
                disabled={offline}
                onClick={() => cmd(m.running ? "stop" : "start")}
              >
                {m.running ? <Pause /> : <Play />}
                {m.running ? "Stop Monitoring" : "Start Monitoring"}
              </button>
            )}
          </div>
          {m.error && <div className="notice red">{m.error}</div>}
          {detail.errors?.length > 0 && (
            <div className="notice">
              Unavailable from OS · {detail.errors.join(", ")}
            </div>
          )}
          {[0, 1, 6].includes(page) && <Host m={m} go={go} />}
          {page === 0 && (
            <>
              <div className="metrics">
                {stats.map(([title, n, Icon, dest], i) => (
                  <button
                    key={title}
                    onClick={() => {
                      go(dest);
                      if (i === 2) F("Critical");
                      if (i === 5) G("Awaiting Approval");
                    }}
                  >
                    <div className="row">
                      <Icon
                        style={{
                          color: [
                            colors[2],
                            colors[1],
                            colors[0],
                            colors[3],
                            colors[5],
                            colors[4],
                          ][i],
                        }}
                      />
                      <ArrowUpRight />
                    </div>
                    <strong>{n}</strong>
                    {title}
                  </button>
                ))}
              </div>

              <div className="gridmain">
                {chart}
                {health}
                {recent}
                {distribution}
              </div>
              <div className="two">
                {workload}
                {anomalies}
              </div>
            </>
          )}
          {page === 1 && (
            <>
              {feed}
              {chart}
              {activity}
            </>
          )}
          {page === 2 && (
            <>
              <div className="two">
                {attack}
                {distribution}
              </div>
              {activity}
            </>
          )}
          {page === 3 && (
            <Card title="Incident register" extra={severities}>
              <Table
                rows={inc.filter(
                  (e) => filter === "All severities" || filter === e.severity,
                )}
                cols={incidentCols}
                click={investigate}
              />
            </Card>
          )}
          {page === 4 && (
            <div className="tri">
              <Card title="Priority queue">
                <input
                  placeholder="Search queue…"
                  value={queue}
                  onChange={(e) => {
                    G(e.target.value);
                    I(0);
                  }}
                />
                {severities}
                <div className="queue">
                  {queueRows.map((e) => (
                    <button
                      className={current?.id === e.id ? "selected" : ""}
                      key={e.id}
                      onClick={() => I(e.incident)}
                    >
                      <div className="row">
                        <b>ZD-{e.incident}</b>
                        <Pill e={e} />
                      </div>
                      {e.category}
                      <small>{e.state}</small>
                    </button>
                  ))}
                  {!queueRows.length && <Empty />}
                </div>
              </Card>
              {current ? (
                <Response
                  key={current.id + "-" + current.control + current.minutes}
                  e={current}
                  {...common}
                />
              ) : (
                <Empty />
              )}
            </div>
          )}
          {page === 5 && (
            <>
              <Vault {...common} />
              {history}
            </>
          )}
          {page === 6 && s && (
            <>
              <div className="two">
                <Card title="System details">
                  <dl>
                    {Object.entries({
                      Computer: h.host,
                      Platform: h.os,
                      Processor: h.cpu,
                      Architecture: h.arch,
                      "Physical cores": h.physical,
                      "Logical cores": h.logical,
                      "Last boot": date(h.boot),
                      "Total RAM": gb(h.ram),
                      "Available memory": gb(s.available),
                      "System disk": gb(s.total),
                      Battery: fmt(s.battery, "%"),
                      Processes: s.count,
                    }).map(([k, v]) => (
                      <div key={k}>
                        <dt>{k}</dt>
                        <dd>{String(v ?? "—")}</dd>
                      </div>
                    ))}
                  </dl>
                </Card>
                {workload}
              </div>
              {topology}
              <Card title="Running processes">
                <Table
                  rows={detail.processes}
                  cols={[
                    ["name", "Process"],
                    ["pid", "PID"],
                    [
                      "rss",
                      "Resident memory",
                      (x) => (x.rss == null ? "—" : bytes(x.rss)),
                    ],
                    status,
                  ]}
                />
              </Card>
            </>
          )}
          {page === 7 && (
            <>
              {history}
              <Card title="Requests denied by active controls">
                <Table
                  rows={events.filter((e) => e.status === "Restricted")}
                  cols={[
                    stamp,
                    src,
                    ["user", "User"],
                    res,
                    ["evidence", "Reason"],
                  ]}
                />
              </Card>
            </>
          )}
          {page === 8 && (
            <>
              {anomalies}
              <Card title="Hybrid classification">
                <p>
                  The Random Forest combines system measurements with
                  autoencoder errors. Review scored samples below. Training
                  needs at least ten normal and ten unusual observations. Only
                  label behaviour you have verified.
                </p>
                <p>
                  {Object.values(d.labels).filter((x) => x === false).length}{" "}
                  normal · {Object.values(d.labels).filter(Boolean).length}{" "}
                  unusual
                </p>
                {m.report ? (
                  <>
                    <h3>Holdout · {m.report.test} reviewed samples</h3>
                    <dl>
                      {["accuracy", "precision", "recall", "F1", "AUC"].map(
                        (k) => (
                          <div key={k}>
                            <dt>{k}</dt>
                            <dd>{pct(m.report[k])}</dd>
                          </div>
                        ),
                      )}
                    </dl>
                    <div className="matrix">
                      {m.report.matrix.flat().map((n, i) => (
                        <span key={i}>
                          {["TN", "FP", "FN", "TP"][i]} · {n}
                        </span>
                      ))}
                    </div>
                    <p>
                      Small, sequential samples may be correlated. These results
                      describe your reviewed observations only.
                    </p>
                  </>
                ) : (
                  <small>
                    Waiting for a running, calibrated baseline and enough
                    labels.
                  </small>
                )}
              </Card>
              <Card title="Live model">
                <p>
                  Local autoencoder · 48 observations for training and 12 for
                  calibration. Inputs include CPU, memory, process count and
                  incoming and outgoing rates. Three consecutive high errors
                  generate a review signal. Accuracy requires labeled ground
                  truth.
                </p>
                <Table
                  rows={[...m.samples].reverse()}
                  cols={[
                    stamp,
                    ["cpu", "CPU %"],
                    ["memory", "RAM %"],
                    ["rx", "In", (x) => speed(x.rx)],
                    ["tx", "Out", (x) => speed(x.tx)],
                    ["mse", "MSE", (x) => x.mse?.toFixed(4) ?? "—"],
                    ["vote", "Unusual vote", (x) => fmt(x.vote, "%")],
                    ["ms", "Time (ms)"],
                    [
                      "label",
                      "Review",
                      (x) =>
                        x.mse == null ? (
                          "Calibrating"
                        ) : (
                          <div className="tools">
                            {d.labels[x.at] != null
                              ? d.labels[x.at]
                                ? "Unusual"
                                : "Normal"
                              : "Unlabeled"}
                            {admin &&
                              [false, true].map((unusual) => (
                                <button
                                  key={String(unusual)}
                                  onClick={() =>
                                    ask(
                                      "Label " +
                                        time(x.at) +
                                        " as " +
                                        (unusual ? "unusual" : "normal") +
                                        " for local training?",
                                      () => cmd("label", { at: x.at, unusual }),
                                    )
                                  }
                                >
                                  {unusual ? "Unusual" : "Normal"}
                                </button>
                              ))}
                          </div>
                        ),
                    ],
                  ]}
                />
              </Card>
            </>
          )}
          {page === 9 && (
            <>
              <Card
                title="Security report"
                extra={
                  <button onClick={() => window.print()}>Print / PDF</button>
                }
              >
                <p>
                  {date(Date.now())} · {h.host || "No host sample"} · Latest{" "}
                  {events.length} observations
                </p>
                <button
                  onClick={() =>
                    exportRows(
                      {
                        generated: new Date(),
                        samples: m.samples,
                        events,
                        incidents: inc,
                        actions: d.actions,
                      },
                      "zero-defend",
                    )
                  }
                >
                  <Download />
                  Export JSON
                </button>
                {stats.map(([k, v]) => (
                  <div className="line row" key={k}>
                    {k}
                    <strong>{v}</strong>
                  </div>
                ))}
              </Card>
              <div className="two">
                {chart}
                {timeline}
                {attack}
                {distribution}
              </div>
            </>
          )}
          {page === 10 && (
            <Card title="Audit trail">
              <Table
                rows={d.logs}
                cols={[
                  ["at", "Timestamp", (l) => date(l.at)],
                  ["operator", "Operator"],
                  ["incident_id", "Incident"],
                  ["detail", "Activity"],
                ]}
              />
            </Card>
          )}
          {page === 11 && <Config {...common} />}
          <footer>
            ZERO DEFEND · Local system and application gateway · Up to 400
            recent events and 300 older incidents
          </footer>{" "}
        </motion.div>
      </main>
      {panel && (
        <>
          <div className="veil" onClick={() => B("")} />
          <div className="drawer">
            <button aria-label="Close" onClick={() => B("")}>
              <X />
            </button>

            {panel === "profile" && (
              <Card title={d.username}>
                <p>{d.role}</p>
                <button onClick={() => cmd("logout")}>
                  <LogOut /> Sign out
                </button>
              </Card>
            )}
            {panel === "health" && health}
            {panel === "notifications" && (
              <Card title="Latest detections">
                {inc.slice(0, 15).map((e) => (
                  <button
                    key={e.id}
                    className="line row"
                    onClick={() => investigate(e)}
                  >
                    ZD-{e.incident} · {e.category}
                    <Pill e={e} />
                  </button>
                ))}
              </Card>
            )}
            {panel === "event" && (
              <Card title={focus.kind}>
                <p>
                  {date(focus.at)} · {focus.origin}
                </p>
                <p>
                  {focus.source} · {focus.user} · {focus.resource}
                </p>
                <p>
                  {focus.status} · {focus.evidence}
                </p>
              </Card>
            )}
          </div>
        </>
      )}
      <dialog ref={dialog} onCancel={() => V(null)}>
        <h3>Confirm decision</h3>
        <p>{confirm?.text}</p>
        <div className="tools end">
          <button onClick={() => V(null)}>Cancel</button>
          <button
            className="primary"
            onClick={() => {
              confirm.fn();
              V(null);
            }}
          >
            Confirm
          </button>
        </div>
      </dialog>
      {flash}
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
