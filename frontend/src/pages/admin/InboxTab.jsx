import { useState } from "react";
import { toast } from "sonner";
import api from "@/lib/api";
import { InboxToolbar, ItemActions, useInbox, Badge, CATEGORY_LABELS, INBOX_KIND_LABELS } from "./shared";

const TYPE_FILTERS = [
  { id: "all", label: "All" },
  { id: "dmca", label: "DMCA" },
  { id: "contact", label: "Messages" },
  { id: "bug", label: "Bug reports" },
  { id: "appeal", label: "Appeals" },
];

function DmcaCard({ r, onChanged }) {
  return (
    <div
      key={r.id}
      data-testid={`admin-dmca-item-${r.id}`}
      className={`rounded-xl border-2 bg-card p-4 ${!r.read ? "border-l-4 border-l-primary border-border" : "border-border"}`}
    >
      <div className="mb-2 flex flex-wrap items-center gap-2">
        {!r.read && <Badge tone="primary">New</Badge>}
        <Badge tone="muted">{INBOX_KIND_LABELS.dmca}</Badge>
        <span className="font-mono text-xs text-muted-foreground">{r.id}</span>
        <span className="font-nunito text-xs text-muted-foreground">{r.created_at ? new Date(r.created_at).toLocaleString() : ""}</span>
      </div>
      <p className="font-fredoka text-sm font-semibold text-foreground">
        {r.name} <span className="font-normal text-muted-foreground">· {r.email}</span>
      </p>
      <p className="mt-2 font-nunito text-sm text-foreground"><strong>Work:</strong> {r.copyrighted_work}</p>
      <p className="mt-1 break-all font-nunito text-sm text-foreground"><strong>URL:</strong> {r.infringing_url}</p>
      {r.description && <p className="mt-1 font-nunito text-sm text-muted-foreground">{r.description}</p>}
      <div className="mt-3 border-t-2 border-dashed border-border pt-3">
        <ItemActions item={r} kind="dmca" onChanged={onChanged} />
      </div>
    </div>
  );
}

function ContactCard({ m, onChanged }) {
  return (
    <div
      key={m.id}
      data-testid={`admin-contact-item-${m.id}`}
      className={`rounded-xl border-2 bg-card p-4 ${!m.read ? "border-l-4 border-l-primary border-border" : "border-border"}`}
    >
      <div className="mb-2 flex flex-wrap items-center gap-2">
        {!m.read && <Badge tone="primary">New</Badge>}
        <Badge tone="muted">{INBOX_KIND_LABELS.contact}</Badge>
        <Badge tone="secondary">{CATEGORY_LABELS[m.category] || m.category}</Badge>
        <span className="font-nunito text-xs text-muted-foreground">{m.created_at ? new Date(m.created_at).toLocaleString() : ""}</span>
      </div>
      <p className="font-fredoka text-sm font-semibold text-foreground">{m.subject}</p>
      <p className="font-nunito text-xs text-muted-foreground">{m.name} · {m.email}</p>
      <p className="mt-2 whitespace-pre-line font-nunito text-sm text-foreground">{m.message}</p>
      <div className="mt-3 border-t-2 border-dashed border-border pt-3">
        <ItemActions item={m} kind="contact" onChanged={onChanged} />
      </div>
    </div>
  );
}

function BugCard({ b, onChanged }) {
  return (
    <div
      key={b.id}
      data-testid={`admin-bug-item-${b.id}`}
      className={`rounded-xl border-2 bg-card p-4 ${!b.read ? "border-l-4 border-l-primary border-border" : "border-border"}`}
    >
      <div className="mb-2 flex flex-wrap items-center gap-2">
        {!b.read && <Badge tone="primary">New</Badge>}
        <Badge tone="muted">{INBOX_KIND_LABELS.bug}</Badge>
        <span className="font-mono text-xs text-muted-foreground">{b.id}</span>
        <span className="font-nunito text-xs text-muted-foreground">{b.created_at ? new Date(b.created_at).toLocaleString() : ""}</span>
      </div>
      <p className="font-fredoka text-sm font-semibold text-foreground">{b.summary}</p>
      <p className="font-nunito text-xs text-muted-foreground">{b.name} · {b.email}</p>
      <p className="mt-2 whitespace-pre-line font-nunito text-sm text-foreground"><strong>Steps:</strong> {b.steps}</p>
      {b.where && <p className="mt-1 break-all font-nunito text-sm text-muted-foreground"><strong>Where:</strong> {b.where}</p>}
      {b.environment && <p className="mt-1 font-nunito text-sm text-muted-foreground"><strong>Environment:</strong> {b.environment}</p>}
      {b.context && Object.keys(b.context).length > 0 && (
        <div data-testid={`admin-bug-context-${b.id}`} className="mt-2 rounded-lg border-2 border-dashed border-border bg-muted/40 p-2.5">
          <p className="mb-1 font-vt323 text-[11px] uppercase tracking-wider text-muted-foreground">Auto-captured</p>
          <dl className="grid gap-0.5 font-mono text-xs text-muted-foreground">
            {Object.entries(b.context).map(([k, v]) => (
              <div key={k} className="flex gap-2">
                <dt className="shrink-0 text-foreground">{k}:</dt>
                <dd className="break-all">{v}</dd>
              </div>
            ))}
          </dl>
        </div>
      )}
      <div className="mt-3 border-t-2 border-dashed border-border pt-3">
        <ItemActions item={b} kind="bug" onChanged={onChanged} />
      </div>
    </div>
  );
}

function AppealCard({ a, onChanged }) {
  const [busy, setBusy] = useState(false);
  const resolve = async (action) => {
    setBusy(true);
    try {
      const { data } = await api.post(`/admin/appeal/${action}`, { id: a.id });
      onChanged(data);
      window.dispatchEvent(new Event("admin:refresh-counts"));
      toast.success(action === "approve" ? "Approved — this text can now be resubmitted" : "Appeal dismissed");
    } catch {
      toast.error("Couldn't update the appeal.");
    } finally {
      setBusy(false);
    }
  };
  return (
    <div
      key={a.id}
      data-testid={`admin-appeal-item-${a.id}`}
      className={`rounded-xl border-2 bg-card p-4 ${!a.read ? "border-l-4 border-l-primary border-border" : "border-border"}`}
    >
      <div className="mb-2 flex flex-wrap items-center gap-2">
        {!a.read && <Badge tone="primary">New</Badge>}
        <Badge tone="muted">{INBOX_KIND_LABELS.appeal}</Badge>
        {a.context && <Badge tone="secondary">{a.context}</Badge>}
        {a.outcome === "approved" && <Badge tone="primary">Approved</Badge>}
        {a.outcome === "dismissed" && <Badge tone="muted">Dismissed</Badge>}
        <span className="font-nunito text-xs text-muted-foreground">{a.created_at ? new Date(a.created_at).toLocaleString() : ""}</span>
      </div>
      <p className="font-nunito text-xs text-muted-foreground">
        {a.user_name || "Member"}{a.user_email ? ` · ${a.user_email}` : ""} · field: <span className="font-mono">{a.field}</span>
      </p>
      <div className="mt-2 rounded-lg border-2 border-dashed border-border bg-muted/40 p-2.5">
        <p className="mb-1 font-vt323 text-[11px] uppercase tracking-wider text-muted-foreground">Rejected text</p>
        <p className="whitespace-pre-line break-words font-nunito text-sm text-foreground">{a.text}</p>
      </div>
      {a.reason && <p className="mt-2 font-nunito text-sm text-muted-foreground"><strong>Reason shown:</strong> {a.reason}</p>}
      <div className="mt-3 flex flex-wrap items-center gap-2 border-t-2 border-dashed border-border pt-3">
        {!a.outcome && (
          <>
            <button
              type="button"
              data-testid={`admin-appeal-approve-${a.id}`}
              disabled={busy}
              onClick={() => resolve("approve")}
              className="rounded-lg border-2 border-b-4 border-primary/60 bg-primary px-3 py-1.5 font-fredoka text-xs font-semibold text-primary-foreground transition-transform active:translate-y-0.5 active:border-b-2 disabled:opacity-60"
            >
              Approve &amp; allow
            </button>
            <button
              type="button"
              data-testid={`admin-appeal-dismiss-${a.id}`}
              disabled={busy}
              onClick={() => resolve("dismiss")}
              className="rounded-lg border-2 border-border bg-card px-3 py-1.5 font-fredoka text-xs font-semibold text-muted-foreground transition-colors hover:bg-muted disabled:opacity-60"
            >
              Dismiss
            </button>
          </>
        )}
        <ItemActions item={a} kind="appeal" onChanged={onChanged} />
      </div>
    </div>
  );
}

export default function InboxTab() {
  const dmca = useInbox("dmca");
  const contact = useInbox("contact");
  const bug = useInbox("bug");
  const appeal = useInbox("appeal");
  const [typeFilter, setTypeFilter] = useState("all");

  const hooks = { dmca, contact, bug, appeal };
  const archived = dmca.archived;
  const setArchived = (v) => { dmca.setArchived(v); contact.setArchived(v); bug.setArchived(v); appeal.setArchived(v); };

  const items = [
    ...dmca.items.map((x) => ({ ...x, _kind: "dmca" })),
    ...contact.items.map((x) => ({ ...x, _kind: "contact" })),
    ...bug.items.map((x) => ({ ...x, _kind: "bug" })),
    ...appeal.items.map((x) => ({ ...x, _kind: "appeal" })),
  ].sort((a, b) => new Date(b.created_at || 0) - new Date(a.created_at || 0));

  const visible = typeFilter === "all" ? items : items.filter((x) => x._kind === typeFilter);

  const markAllRead = async () => {
    const kindsPresent = [...new Set(visible.filter((x) => !x.read).map((x) => x._kind))];
    await Promise.all(kindsPresent.map((k) => hooks[k].markAllRead()));
  };

  return (
    <div data-testid="admin-inbox-panel">
      <div className="mb-4 flex flex-wrap gap-2">
        {TYPE_FILTERS.map((f) => (
          <button
            key={f.id}
            data-testid={`admin-inbox-type-${f.id}`}
            onClick={() => setTypeFilter(f.id)}
            className={`rounded-lg border-2 px-3 py-1.5 font-fredoka text-xs font-semibold transition-colors ${
              typeFilter === f.id ? "border-primary bg-primary text-primary-foreground" : "border-border bg-card text-muted-foreground hover:bg-muted"
            }`}
          >
            {f.label}
          </button>
        ))}
      </div>

      <InboxToolbar kind="inbox" archived={archived} setArchived={setArchived} items={visible} onMarkAllRead={markAllRead} />

      <div data-testid="admin-inbox-list" className="flex flex-col gap-3">
        {visible.length === 0 ? (
          <p className="font-nunito text-sm text-muted-foreground">
            {archived ? "No archived items." : "Nothing here — inbox is clear."}
          </p>
        ) : (
          visible.map((item) => {
            const onChanged = (updated) => hooks[item._kind].patchItem({ ...updated, _kind: item._kind });
            if (item._kind === "dmca") return <DmcaCard key={item.id} r={item} onChanged={onChanged} />;
            if (item._kind === "contact") return <ContactCard key={item.id} m={item} onChanged={onChanged} />;
            if (item._kind === "appeal") return <AppealCard key={item.id} a={item} onChanged={onChanged} />;
            return <BugCard key={item.id} b={item} onChanged={onChanged} />;
          })
        )}
      </div>
    </div>
  );
}
