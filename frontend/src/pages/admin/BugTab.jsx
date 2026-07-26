import { InboxToolbar, ItemActions, useInbox, Badge } from "./shared";

export default function BugTab() {
  const { items, archived, setArchived, patchItem, markAllRead } = useInbox("bug");
  return (
        <div>
          <InboxToolbar kind="bug" archived={archived} setArchived={setArchived} items={items} onMarkAllRead={markAllRead} />
          <div data-testid="admin-bug-list" className="flex flex-col gap-3">
            {items.length === 0 ? (
              <p className="font-nunito text-sm text-muted-foreground">
                {archived ? "No archived bug reports." : "No bug reports yet."}
              </p>
            ) : (
              items.map((b) => (
                <div
                  key={b.id}
                  data-testid={`admin-bug-item-${b.id}`}
                  className={`rounded-xl border-2 bg-card p-4 ${!b.read ? "border-l-4 border-l-primary border-border" : "border-border"}`}
                >
                  <div className="mb-2 flex flex-wrap items-center gap-2">
                    {!b.read && <Badge tone="primary">New</Badge>}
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
                      <p className="mb-1 font-vt323 text-xs uppercase tracking-wider text-muted-foreground">Auto-captured</p>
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
                    <ItemActions item={b} kind="bug" onChanged={(u) => patchItem(u)} />
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
  );
}
