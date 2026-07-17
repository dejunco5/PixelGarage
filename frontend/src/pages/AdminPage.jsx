import { useState, useEffect, useCallback } from "react";
import { Navigate } from "react-router-dom";
import { toast } from "sonner";
import { ShieldAlert, Users, ShieldCheck, MessageSquare, Search, Loader2, Crown, UserCog, Trash2 } from "lucide-react";
import api from "@/lib/api";
import { useAuth } from "@/context/AuthContext";

const TABS = [
  { id: "users", label: "Users", Icon: Users },
  { id: "dmca", label: "DMCA requests", Icon: ShieldCheck },
  { id: "contact", label: "Messages", Icon: MessageSquare },
];

const CATEGORY_LABELS = {
  bug: "Bug report",
  feature: "Feature request",
  question: "General question",
  other: "Other",
};

function Badge({ children, tone = "muted" }) {
  const tones = {
    primary: "border-primary/40 bg-primary/10 text-primary",
    secondary: "border-secondary/40 bg-secondary/10 text-secondary",
    muted: "border-border bg-card text-muted-foreground",
  };
  return (
    <span className={`rounded-full border-2 px-2.5 py-0.5 font-vt323 text-xs uppercase tracking-wider ${tones[tone]}`}>
      {children}
    </span>
  );
}

export default function AdminPage() {
  const { user } = useAuth();
  const [tab, setTab] = useState("users");
  const [search, setSearch] = useState("");
  const [users, setUsers] = useState([]);
  const [dmca, setDmca] = useState([]);
  const [contact, setContact] = useState([]);
  const [loading, setLoading] = useState(false);
  const [busyEmail, setBusyEmail] = useState(null);

  const loadUsers = useCallback(async (q = "") => {
    setLoading(true);
    try {
      const { data } = await api.get(`/admin/users?search=${encodeURIComponent(q)}`);
      setUsers(data.users || []);
    } catch {
      toast.error("Could not load users.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!user?.is_admin) return;
    if (tab === "users") loadUsers(search);
    if (tab === "dmca") {
      setLoading(true);
      api.get("/admin/dmca").then(({ data }) => setDmca(data.requests || [])).catch(() => toast.error("Could not load DMCA requests.")).finally(() => setLoading(false));
    }
    if (tab === "contact") {
      setLoading(true);
      api.get("/admin/contact").then(({ data }) => setContact(data.messages || [])).catch(() => toast.error("Could not load messages.")).finally(() => setLoading(false));
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [tab, user?.is_admin]);

  if (user && !user.is_admin) return <Navigate to="/home" replace />;

  const setRole = async (email, grant) => {
    setBusyEmail(email);
    try {
      const { data } = await api.post(`/admin/users/${grant ? "grant" : "revoke"}`, { email });
      setUsers((list) => list.map((u) => (u.email === email ? data : u)));
      toast.success(`${grant ? "Granted" : "Revoked"} admin for ${email}`);
    } catch (err) {
      const detail = err.response?.data?.detail;
      toast.error(typeof detail === "string" ? detail : "Action failed.");
    } finally {
      setBusyEmail(null);
    }
  };

  return (
    <div data-testid="admin-page">
      <div className="mb-3 flex items-center gap-3">
        <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary/15 text-primary">
          <ShieldAlert className="h-5 w-5" />
        </span>
        <h1 className="font-fredoka text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
          Admin
        </h1>
      </div>
      <p className="mb-8 max-w-2xl font-nunito text-base text-muted-foreground">
        Manage admin roles, and review DMCA takedown requests and contact messages. Admins
        automatically receive Pro privileges.
      </p>

      <div className="mb-6 flex flex-wrap gap-2">
        {TABS.map(({ id, label, Icon }) => (
          <button
            key={id}
            data-testid={`admin-tab-${id}`}
            onClick={() => setTab(id)}
            className={`flex items-center gap-2 rounded-xl border-2 px-4 py-2 font-fredoka text-sm font-semibold transition-colors ${
              tab === id ? "border-primary bg-primary text-primary-foreground" : "border-border bg-card text-muted-foreground hover:bg-muted"
            }`}
          >
            <Icon className="h-4 w-4" /> {label}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="flex h-40 items-center justify-center">
          <Loader2 className="h-6 w-6 animate-spin text-primary" />
        </div>
      ) : tab === "users" ? (
        <div>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              loadUsers(search);
            }}
            className="mb-5 flex max-w-md items-center gap-2"
          >
            <div className="relative flex-1">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
              <input
                data-testid="admin-user-search"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search by email or name…"
                className="w-full rounded-xl border-2 border-border bg-card py-2.5 pl-9 pr-3 font-nunito text-sm text-foreground outline-none focus:border-primary"
              />
            </div>
            <button data-testid="admin-user-search-btn" type="submit" className="btn-ghost-cozy px-4 py-2.5 text-sm">
              Search
            </button>
          </form>

          <div data-testid="admin-users-list" className="flex flex-col gap-2">
            {users.length === 0 ? (
              <p className="font-nunito text-sm text-muted-foreground">No users found.</p>
            ) : (
              users.map((u) => (
                <div
                  key={u.user_id}
                  data-testid={`admin-user-${u.user_id}`}
                  className="flex flex-wrap items-center justify-between gap-3 rounded-xl border-2 border-border bg-card p-3"
                >
                  <div className="flex items-center gap-3">
                    {u.picture ? (
                      <img src={u.picture} alt="" className="h-9 w-9 rounded-full object-cover" />
                    ) : (
                      <span className="flex h-9 w-9 items-center justify-center rounded-full bg-primary/15 text-primary">
                        <UserCog className="h-4 w-4" />
                      </span>
                    )}
                    <div className="min-w-0">
                      <p className="font-fredoka text-sm font-semibold text-foreground">{u.name || "—"}</p>
                      <p className="truncate font-nunito text-xs text-muted-foreground">{u.email}</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    {u.is_admin && <Badge tone="primary">Admin</Badge>}
                    {u.is_pro && (
                      <Badge tone="secondary">
                        <Crown className="mr-1 inline h-3 w-3 align-[-1px]" />Pro
                      </Badge>
                    )}
                    {u.is_bootstrap ? (
                      <Badge>Owner</Badge>
                    ) : u.is_admin ? (
                      <button
                        data-testid={`admin-revoke-${u.user_id}`}
                        onClick={() => setRole(u.email, false)}
                        disabled={busyEmail === u.email}
                        className="flex items-center gap-1.5 rounded-lg border-2 border-destructive/50 bg-destructive/10 px-3 py-1.5 font-fredoka text-xs font-semibold text-destructive transition-colors hover:bg-destructive hover:text-destructive-foreground disabled:opacity-50"
                      >
                        {busyEmail === u.email ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Trash2 className="h-3.5 w-3.5" />}
                        Revoke admin
                      </button>
                    ) : (
                      <button
                        data-testid={`admin-grant-${u.user_id}`}
                        onClick={() => setRole(u.email, true)}
                        disabled={busyEmail === u.email}
                        className="flex items-center gap-1.5 rounded-lg border-2 border-primary/50 bg-primary/10 px-3 py-1.5 font-fredoka text-xs font-semibold text-primary transition-colors hover:bg-primary hover:text-primary-foreground disabled:opacity-50"
                      >
                        {busyEmail === u.email ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <ShieldCheck className="h-3.5 w-3.5" />}
                        Make admin
                      </button>
                    )}
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      ) : tab === "dmca" ? (
        <div data-testid="admin-dmca-list" className="flex flex-col gap-3">
          {dmca.length === 0 ? (
            <p className="font-nunito text-sm text-muted-foreground">No DMCA requests yet.</p>
          ) : (
            dmca.map((r) => (
              <div key={r.id} className="rounded-xl border-2 border-border bg-card p-4">
                <div className="mb-2 flex flex-wrap items-center gap-2">
                  <span className="font-mono text-xs text-muted-foreground">{r.id}</span>
                  <Badge tone={r.email_sent ? "secondary" : "muted"}>{r.email_sent ? "emailed" : "stored only"}</Badge>
                  <span className="font-nunito text-xs text-muted-foreground">{r.created_at?.slice(0, 16).replace("T", " ")}</span>
                </div>
                <p className="font-fredoka text-sm font-semibold text-foreground">
                  {r.name} <span className="font-normal text-muted-foreground">· {r.email}</span>
                </p>
                <p className="mt-2 font-nunito text-sm text-foreground"><strong>Work:</strong> {r.copyrighted_work}</p>
                <p className="mt-1 font-nunito text-sm text-foreground break-all"><strong>URL:</strong> {r.infringing_url}</p>
                {r.description && <p className="mt-1 font-nunito text-sm text-muted-foreground">{r.description}</p>}
              </div>
            ))
          )}
        </div>
      ) : (
        <div data-testid="admin-contact-list" className="flex flex-col gap-3">
          {contact.length === 0 ? (
            <p className="font-nunito text-sm text-muted-foreground">No messages yet.</p>
          ) : (
            contact.map((m) => (
              <div key={m.id} className="rounded-xl border-2 border-border bg-card p-4">
                <div className="mb-2 flex flex-wrap items-center gap-2">
                  <Badge tone="primary">{CATEGORY_LABELS[m.category] || m.category}</Badge>
                  <Badge tone={m.email_sent ? "secondary" : "muted"}>{m.email_sent ? "emailed" : "stored only"}</Badge>
                  <span className="font-nunito text-xs text-muted-foreground">{m.created_at?.slice(0, 16).replace("T", " ")}</span>
                </div>
                <p className="font-fredoka text-sm font-semibold text-foreground">
                  {m.subject}
                </p>
                <p className="font-nunito text-xs text-muted-foreground">{m.name} · {m.email}</p>
                <p className="mt-2 whitespace-pre-line font-nunito text-sm text-foreground">{m.message}</p>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
}
