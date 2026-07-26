import { InboxToolbar, ItemActions, useInbox, Badge, CATEGORY_LABELS } from "./shared";

export default function ContactTab() {
  const { items, archived, setArchived, patchItem, markAllRead } = useInbox("contact");
  return (
        <div>
          <InboxToolbar kind="contact" archived={archived} setArchived={setArchived} items={items} onMarkAllRead={markAllRead} />
          <div data-testid="admin-contact-list" className="flex flex-col gap-3">
            {items.length === 0 ? (
              <p className="font-nunito text-sm text-muted-foreground">
                {archived ? "No archived messages." : "No messages yet."}
              </p>
            ) : (
              items.map((m) => (
                <div
                  key={m.id}
                  data-testid={`admin-contact-item-${m.id}`}
                  className={`rounded-xl border-2 bg-card p-4 ${!m.read ? "border-l-4 border-l-primary border-border" : "border-border"}`}
                >
                  <div className="mb-2 flex flex-wrap items-center gap-2">
                    {!m.read && <Badge tone="primary">New</Badge>}
                    <Badge tone="secondary">{CATEGORY_LABELS[m.category] || m.category}</Badge>
                    <span className="font-nunito text-xs text-muted-foreground">{m.created_at ? new Date(m.created_at).toLocaleString() : ""}</span>
                  </div>
                  <p className="font-fredoka text-sm font-semibold text-foreground">{m.subject}</p>
                  <p className="font-nunito text-xs text-muted-foreground">{m.name} · {m.email}</p>
                  <p className="mt-2 whitespace-pre-line font-nunito text-sm text-foreground">{m.message}</p>
                  <div className="mt-3 border-t-2 border-dashed border-border pt-3">
                    <ItemActions item={m} kind="contact" onChanged={(u) => patchItem(u)} />
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
  );
}
