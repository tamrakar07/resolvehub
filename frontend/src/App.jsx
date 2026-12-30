import { useCallback, useEffect, useState } from "react";
import { api, clearSession, getStoredUser, getToken, storeSession } from "./api.js";

const STATUSES = ["open", "in_progress", "resolved", "closed"];
const PRIORITIES = ["low", "medium", "high", "critical"];
const CATEGORIES = ["hardware", "software", "network", "access", "email", "other"];

const DEMO_ACCOUNTS = [
  { label: "Demo Admin", email: "admin@resolvehub.demo", password: "demo1234" },
  { label: "Demo Agent", email: "agent@resolvehub.demo", password: "demo1234" },
  { label: "Demo Employee", email: "employee@resolvehub.demo", password: "demo1234" },
];

function label(value) {
  return value.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

function formatDate(value) {
  if (!value) return "—";
  return new Date(value).toLocaleString(undefined, {
    day: "numeric", month: "short", year: "numeric",
    hour: "numeric", minute: "2-digit",
  });
}

function Badge({ value }) {
  return <span className={`badge badge-${value}`}>{label(value)}</span>;
}

export default function App() {
  const [user, setUser] = useState(() => (getToken() ? getStoredUser() : null));
  const [view, setView] = useState("dashboard"); // dashboard | tickets | create | detail
  const [selectedTicketId, setSelectedTicketId] = useState(null);

  function handleLogin(token, loggedInUser) {
    storeSession(token, loggedInUser);
    setUser(loggedInUser);
    setView("dashboard");
  }

  function handleLogout() {
    clearSession();
    setUser(null);
    setView("dashboard");
    setSelectedTicketId(null);
  }

  function openTicket(id) {
    setSelectedTicketId(id);
    setView("detail");
  }

  if (!user) return <AuthPage onLogin={handleLogin} />;

  return (
    <div className="layout">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">R</div>
          <div>
            <strong>ResolveHub</strong>
            <small>IT Helpdesk</small>
          </div>
        </div>
        <nav>
          <button className={view === "dashboard" ? "nav active" : "nav"}
            onClick={() => setView("dashboard")}>Dashboard</button>
          <button className={view === "tickets" || view === "detail" ? "nav active" : "nav"}
            onClick={() => setView("tickets")}>
            {user.role === "employee" ? "My Tickets" : "All Tickets"}
          </button>
          <button className={view === "create" ? "nav active" : "nav"}
            onClick={() => setView("create")}>Raise a Ticket</button>
        </nav>
        <div className="sidebar-user">
          <strong>{user.name}</strong>
          <small>{user.email}</small>
          <Badge value={user.role} />
          <button className="btn btn-ghost" onClick={handleLogout}>Log out</button>
        </div>
      </aside>

      <main className="content">
        {view === "dashboard" && <Dashboard user={user} openTicket={openTicket} />}
        {view === "tickets" && <TicketList user={user} openTicket={openTicket} />}
        {view === "create" && (
          <CreateTicket onCreated={(ticket) => openTicket(ticket.id)} />
        )}
        {view === "detail" && selectedTicketId && (
          <TicketDetail
            ticketId={selectedTicketId}
            user={user}
            onBack={() => setView("tickets")}
          />
        )}
      </main>
    </div>
  );
}

function AuthPage({ onLogin }) {
  const [mode, setMode] = useState("login");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event) {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      const data = mode === "login"
        ? await api.login(email, password)
        : await api.register(name, email, password);
      onLogin(data.access_token, data.user);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function demoLogin(account) {
    setError("");
    setBusy(true);
    try {
      const data = await api.login(account.email, account.password);
      onLogin(data.access_token, data.user);
    } catch (err) {
      setError(
        err.message +
        " (Demo accounts need the seed script: run `python seed.py` in the backend folder.)"
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="auth-page">
      <section className="auth-intro">
        <div className="brand">
          <div className="brand-mark">R</div>
          <div>
            <strong>ResolveHub</strong>
            <small>IT Helpdesk &amp; Ticket Management</small>
          </div>
        </div>
        <h1>Every IT issue, tracked from raised to resolved.</h1>
        <p>
          Employees raise tickets, admins assign them, agents resolve them —
          with priorities, SLA due dates, comments and a full activity history.
        </p>
        <ul>
          <li>Role-based access: admin, agent, employee</li>
          <li>Search, filters and pagination on every ticket list</li>
          <li>Dashboard with status, priority and workload analytics</li>
        </ul>
      </section>

      <section className="auth-card">
        <h2>{mode === "login" ? "Sign in" : "Create account"}</h2>
        {error && <div className="alert alert-error">{error}</div>}
        <form onSubmit={submit}>
          {mode === "register" && (
            <label>
              Full name
              <input value={name} onChange={(e) => setName(e.target.value)} required />
            </label>
          )}
          <label>
            Email
            <input type="email" value={email}
              onChange={(e) => setEmail(e.target.value)} required />
          </label>
          <label>
            Password
            <input type="password" value={password}
              onChange={(e) => setPassword(e.target.value)} required minLength={8} />
          </label>
          <button className="btn btn-primary btn-block" disabled={busy}>
            {busy ? "Please wait…" : mode === "login" ? "Sign in" : "Create account"}
          </button>
        </form>
        <p className="muted center">
          {mode === "login" ? "New here? " : "Already have an account? "}
          <button className="link" onClick={() => setMode(mode === "login" ? "register" : "login")}>
            {mode === "login" ? "Create an account" : "Sign in"}
          </button>
        </p>

        <div className="demo-box">
          <h3>Try the demo</h3>
          <p className="muted">One-click sign-in with seeded demo accounts:</p>
          <div className="demo-buttons">
            {DEMO_ACCOUNTS.map((account) => (
              <button key={account.email} className="btn btn-secondary"
                disabled={busy} onClick={() => demoLogin(account)}>
                {account.label}
              </button>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
}

function StatCard({ title, value, tone }) {
  return (
    <div className={`stat-card ${tone || ""}`}>
      <span>{title}</span>
      <strong>{value}</strong>
    </div>
  );
}

function BarChart({ title, data }) {
  const entries = Object.entries(data || {});
  const max = Math.max(1, ...entries.map(([, value]) => value));
  return (
    <div className="panel">
      <h3>{title}</h3>
      {entries.map(([key, value]) => (
        <div className="bar-row" key={key}>
          <span className="bar-label">{label(key)}</span>
          <div className="bar-track">
            <div className={`bar-fill bar-${key}`} style={{ width: `${(value / max) * 100}%` }} />
          </div>
          <span className="bar-value">{value}</span>
        </div>
      ))}
    </div>
  );
}

function Dashboard({ user, openTicket }) {
  const [stats, setStats] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api.dashboardStats().then(setStats).catch((err) => setError(err.message));
  }, []);

  if (error) return <div className="alert alert-error">{error}</div>;
  if (!stats) return <p className="muted">Loading dashboard…</p>;

  return (
    <>
      <header className="page-header">
        <div>
          <h1>Dashboard</h1>
          <p className="muted">
            {user.role === "employee"
              ? "An overview of your tickets."
              : "Organisation-wide ticket overview."}
          </p>
        </div>
      </header>

      <div className="stat-grid">
        <StatCard title="Total tickets" value={stats.total_tickets} />
        <StatCard title="Open" value={stats.open_tickets} tone="tone-amber" />
        <StatCard title="In progress" value={stats.in_progress_tickets} tone="tone-teal" />
        <StatCard title="Resolved" value={stats.resolved_tickets} tone="tone-green" />
        <StatCard title="Overdue (SLA)" value={stats.overdue_tickets} tone="tone-red" />
        <StatCard title="Unassigned" value={stats.unassigned_tickets} />
      </div>

      <div className="panel-grid">
        <BarChart title="Tickets by status" data={stats.by_status} />
        <BarChart title="Tickets by priority" data={stats.by_priority} />
        <BarChart title="Tickets by category" data={stats.by_category} />
      </div>

      {stats.agent_workload.length > 0 && (
        <div className="panel">
          <h3>Agent workload</h3>
          <table className="table">
            <thead>
              <tr><th>Agent</th><th>Active tickets</th><th>Resolved / closed</th></tr>
            </thead>
            <tbody>
              {stats.agent_workload.map((agent) => (
                <tr key={agent.agent_id}>
                  <td>{agent.agent_name}</td>
                  <td>{agent.open_tickets}</td>
                  <td>{agent.resolved_tickets}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <div className="panel">
        <h3>Recent tickets</h3>
        <TicketTable tickets={stats.recent_tickets} openTicket={openTicket} />
      </div>
    </>
  );
}

function TicketTable({ tickets, openTicket }) {
  if (!tickets.length) return <p className="muted">No tickets found.</p>;
  return (
    <table className="table">
      <thead>
        <tr>
          <th>#</th><th>Title</th><th>Category</th><th>Priority</th>
          <th>Status</th><th>Requester</th><th>Assignee</th><th>Due (SLA)</th>
        </tr>
      </thead>
      <tbody>
        {tickets.map((ticket) => (
          <tr key={ticket.id} className="clickable" onClick={() => openTicket(ticket.id)}>
            <td>{ticket.id}</td>
            <td>
              <strong>{ticket.title}</strong>
              {ticket.is_overdue && <span className="overdue-tag">Overdue</span>}
            </td>
            <td>{label(ticket.category)}</td>
            <td><Badge value={ticket.priority} /></td>
            <td><Badge value={ticket.status} /></td>
            <td>{ticket.requester.name}</td>
            <td>{ticket.assignee ? ticket.assignee.name : <span className="muted">Unassigned</span>}</td>
            <td className={ticket.is_overdue ? "text-red" : ""}>{formatDate(ticket.due_date)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function TicketList({ user, openTicket }) {
  const [filters, setFilters] = useState({
    search: "", status: "", priority: "", category: "", overdue: false,
  });
  const [page, setPage] = useState(1);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

  const load = useCallback(() => {
    api.listTickets({ ...filters, page, page_size: 10 })
      .then(setResult)
      .catch((err) => setError(err.message));
  }, [filters, page]);

  useEffect(() => { load(); }, [load]);

  function updateFilter(key, value) {
    setFilters((prev) => ({ ...prev, [key]: value }));
    setPage(1);
  }

  return (
    <>
      <header className="page-header">
        <div>
          <h1>{user.role === "employee" ? "My Tickets" : "All Tickets"}</h1>
          <p className="muted">Search and filter tickets. Click a row to open it.</p>
        </div>
      </header>

      <div className="panel">
        <div className="filters">
          <input
            placeholder="Search title or description…"
            value={filters.search}
            onChange={(e) => updateFilter("search", e.target.value)}
          />
          <select value={filters.status} onChange={(e) => updateFilter("status", e.target.value)}>
            <option value="">All statuses</option>
            {STATUSES.map((s) => <option key={s} value={s}>{label(s)}</option>)}
          </select>
          <select value={filters.priority} onChange={(e) => updateFilter("priority", e.target.value)}>
            <option value="">All priorities</option>
            {PRIORITIES.map((p) => <option key={p} value={p}>{label(p)}</option>)}
          </select>
          <select value={filters.category} onChange={(e) => updateFilter("category", e.target.value)}>
            <option value="">All categories</option>
            {CATEGORIES.map((c) => <option key={c} value={c}>{label(c)}</option>)}
          </select>
          <label className="checkbox">
            <input type="checkbox" checked={filters.overdue}
              onChange={(e) => updateFilter("overdue", e.target.checked)} />
            Overdue only
          </label>
        </div>

        {error && <div className="alert alert-error">{error}</div>}
        {!result ? <p className="muted">Loading tickets…</p> : (
          <>
            <TicketTable tickets={result.items} openTicket={openTicket} />
            <div className="pagination">
              <span className="muted">
                {result.total} ticket(s) · page {result.page} of {result.total_pages}
              </span>
              <div>
                <button className="btn btn-secondary" disabled={page <= 1}
                  onClick={() => setPage(page - 1)}>Previous</button>
                <button className="btn btn-secondary" disabled={page >= result.total_pages}
                  onClick={() => setPage(page + 1)}>Next</button>
              </div>
            </div>
          </>
        )}
      </div>
    </>
  );
}

function CreateTicket({ onCreated }) {
  const [form, setForm] = useState({
    title: "", description: "", category: "software", priority: "medium",
  });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event) {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      const ticket = await api.createTicket(form);
      onCreated(ticket);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <header className="page-header">
        <div>
          <h1>Raise a Ticket</h1>
          <p className="muted">
            Describe the issue clearly. An SLA due date is set automatically
            based on priority (critical: 4 hours, high: 24 hours,
            medium: 3 days, low: 7 days).
          </p>
        </div>
      </header>
      <div className="panel narrow">
        {error && <div className="alert alert-error">{error}</div>}
        <form onSubmit={submit}>
          <label>
            Title
            <input value={form.title} required minLength={5} maxLength={200}
              placeholder="e.g. Laptop not connecting to office Wi-Fi"
              onChange={(e) => setForm({ ...form, title: e.target.value })} />
          </label>
          <label>
            Description
            <textarea value={form.description} required minLength={10} rows={6}
              placeholder="What happened, when did it start, and what have you already tried?"
              onChange={(e) => setForm({ ...form, description: e.target.value })} />
          </label>
          <div className="form-row">
            <label>
              Category
              <select value={form.category}
                onChange={(e) => setForm({ ...form, category: e.target.value })}>
                {CATEGORIES.map((c) => <option key={c} value={c}>{label(c)}</option>)}
              </select>
            </label>
            <label>
              Priority
              <select value={form.priority}
                onChange={(e) => setForm({ ...form, priority: e.target.value })}>
                {PRIORITIES.map((p) => <option key={p} value={p}>{label(p)}</option>)}
              </select>
            </label>
          </div>
          <button className="btn btn-primary" disabled={busy}>
            {busy ? "Submitting…" : "Submit ticket"}
          </button>
        </form>
      </div>
    </>
  );
}

function TicketDetail({ ticketId, user, onBack }) {
  const [ticket, setTicket] = useState(null);
  const [comments, setComments] = useState([]);
  const [activity, setActivity] = useState([]);
  const [agents, setAgents] = useState([]);
  const [commentBody, setCommentBody] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const canManage = user.role === "admin" || user.role === "agent";

  const load = useCallback(async () => {
    try {
      const [ticketData, commentData, activityData] = await Promise.all([
        api.getTicket(ticketId),
        api.listComments(ticketId),
        api.listActivity(ticketId),
      ]);
      setTicket(ticketData);
      setComments(commentData);
      setActivity(activityData);
      if (canManage) {
        const [agentList, adminList] = await Promise.all([
          api.listUsers("agent"), api.listUsers("admin"),
        ]);
        setAgents([...adminList, ...agentList]);
      }
    } catch (err) {
      setError(err.message);
    }
  }, [ticketId, canManage]);

  useEffect(() => { load(); }, [load]);

  async function run(action, successMessage) {
    setError("");
    setNotice("");
    try {
      await action();
      setNotice(successMessage);
      await load();
    } catch (err) {
      setError(err.message);
    }
  }

  if (error && !ticket) {
    return (
      <>
        <button className="link" onClick={onBack}>← Back to tickets</button>
        <div className="alert alert-error">{error}</div>
      </>
    );
  }
  if (!ticket) return <p className="muted">Loading ticket…</p>;

  return (
    <>
      <button className="link" onClick={onBack}>← Back to tickets</button>
      <header className="page-header">
        <div>
          <h1>#{ticket.id} · {ticket.title}</h1>
          <p className="muted">
            Raised by {ticket.requester.name} on {formatDate(ticket.created_at)}
            {ticket.is_overdue && <span className="overdue-tag">Overdue</span>}
          </p>
        </div>
        <div className="badge-row">
          <Badge value={ticket.status} />
          <Badge value={ticket.priority} />
          <Badge value={ticket.category} />
        </div>
      </header>

      {error && <div className="alert alert-error">{error}</div>}
      {notice && <div className="alert alert-success">{notice}</div>}

      <div className="detail-grid">
        <div>
          <div className="panel">
            <h3>Description</h3>
            <p className="pre-wrap">{ticket.description}</p>
            <dl className="meta">
              <div><dt>Assignee</dt><dd>{ticket.assignee ? ticket.assignee.name : "Unassigned"}</dd></div>
              <div><dt>Due date (SLA)</dt><dd>{formatDate(ticket.due_date)}</dd></div>
              <div><dt>Last updated</dt><dd>{formatDate(ticket.updated_at)}</dd></div>
              <div><dt>Resolved at</dt><dd>{formatDate(ticket.resolved_at)}</dd></div>
            </dl>
          </div>

          <div className="panel">
            <h3>Comments</h3>
            {comments.length === 0 && <p className="muted">No comments yet.</p>}
            {comments.map((comment) => (
              <article className="comment" key={comment.id}>
                <header>
                  <strong>{comment.author.name}</strong>
                  <Badge value={comment.author.role} />
                  <span className="muted">{formatDate(comment.created_at)}</span>
                </header>
                <p className="pre-wrap">{comment.body}</p>
              </article>
            ))}
            <form
              onSubmit={(event) => {
                event.preventDefault();
                run(async () => {
                  await api.addComment(ticket.id, commentBody);
                  setCommentBody("");
                }, "Comment added.");
              }}
            >
              <label>
                Add a comment
                <textarea value={commentBody} required rows={3}
                  placeholder="Share an update or ask a question…"
                  onChange={(e) => setCommentBody(e.target.value)} />
              </label>
              <button className="btn btn-primary">Post comment</button>
            </form>
          </div>
        </div>

        <div>
          <div className="panel">
            <h3>Actions</h3>
            {canManage ? (
              <>
                <label>
                  Assign to
                  <select
                    value={ticket.assignee_id || ""}
                    onChange={(e) =>
                      run(
                        () => api.assignTicket(
                          ticket.id, e.target.value ? Number(e.target.value) : null
                        ),
                        "Assignment updated."
                      )
                    }
                  >
                    <option value="">Unassigned</option>
                    {agents.map((agent) => (
                      <option key={agent.id} value={agent.id}>
                        {agent.name} ({label(agent.role)})
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  Status
                  <select
                    value={ticket.status}
                    onChange={(e) =>
                      run(() => api.updateStatus(ticket.id, e.target.value), "Status updated.")
                    }
                  >
                    {STATUSES.map((s) => <option key={s} value={s}>{label(s)}</option>)}
                  </select>
                </label>
              </>
            ) : (
              <>
                <p className="muted">
                  Support will update the status as they work on your ticket.
                  You can close it once your issue is fixed, or reopen it if
                  the problem comes back.
                </p>
                {ticket.status !== "closed" ? (
                  <button className="btn btn-secondary"
                    onClick={() => run(() => api.updateStatus(ticket.id, "closed"), "Ticket closed.")}>
                    Close ticket
                  </button>
                ) : (
                  <button className="btn btn-secondary"
                    onClick={() => run(() => api.updateStatus(ticket.id, "open"), "Ticket reopened.")}>
                    Reopen ticket
                  </button>
                )}
              </>
            )}
            {user.role === "admin" && (
              <button
                className="btn btn-danger"
                onClick={() => {
                  if (window.confirm("Delete this ticket permanently?")) {
                    run(async () => {
                      await api.deleteTicket(ticket.id);
                      onBack();
                    }, "Ticket deleted.");
                  }
                }}
              >
                Delete ticket
              </button>
            )}
          </div>

          <div className="panel">
            <h3>Activity history</h3>
            {activity.length === 0 && <p className="muted">No activity yet.</p>}
            <ul className="activity">
              {activity.map((item) => (
                <li key={item.id}>
                  <span>{item.action}</span>
                  <small className="muted">{formatDate(item.created_at)}</small>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </div>
    </>
  );
}
