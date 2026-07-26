import { InboxToolbar, ItemActions, useInbox, Badge } from "./shared";

export default function DmcaTab() {
  const { items, archived, setArchived, patchItem, markAllRead } = useInbox("dmca");
  return (
        <div>
          <InboxToolbar kind="dmca" archived={archived} setArchived={setArchived} items={items} onMarkAllRead={markAllRead} />
          <div data-testid="admin-dmca-list" className="flex flex-col gap-3">
            {items.length === 0 ? (
              <p className="font-nunito text-sm text-muted-foreground">
                {archived ? "No archived requests." : "No DMCA requests yet."}
              </p>
            ) : (
              items.map((r) => (
                <div
                  key={r.id}
                  data-testid={`admin-dmca-item-${r.id}`}
                  className={`rounded-xl border-2 bg-card p-4 ${!r.read ? "border-l-4 border-l-primary border-border" : "border-border"}`}
                >
                  <div className="mb-2 flex flex-wrap items-center gap-2">
                    {!r.read && <Badge tone="primary">New</Badge>}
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
                    <ItemActions item={r} kind="dmca" onChanged={(u) => patchItem(u)} />
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
  );
}
