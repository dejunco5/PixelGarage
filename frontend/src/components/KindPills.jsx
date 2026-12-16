import { KINDS } from "@/lib/kind";
import { PILL_BASE, PILL_SIZE, PILL_ICON } from "@/components/InfoBlocks";

const CLS = {
  toy: "border-border bg-muted text-foreground",
  fictional: "border-border bg-muted text-foreground",
};

// Toy / Fictional labels for a vehicle (renders nothing for ordinary real vehicles).
export default function KindPills({ item, testid = "kind-pills", className = "", size = "md" }) {
  const ids = [item?.is_toy && "toy", item?.is_fictional && "fictional"].filter(Boolean);
  if (!ids.length) return null;
  return (
    <span className={`inline-flex flex-wrap items-center gap-1.5 ${className}`} data-testid={testid}>
      {KINDS.filter((k) => ids.includes(k.id)).map(({ id, label, Icon }) => (
        <span
          key={id}
          data-testid={`${testid}-${id}`}
          className={`${PILL_BASE} ${PILL_SIZE[size]} ${CLS[id]}`}
        >
          <Icon className={PILL_ICON[size]} /> {label}
        </span>
      ))}
    </span>
  );
}
