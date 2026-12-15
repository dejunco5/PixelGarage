import { KINDS } from "@/lib/kind";
import { PILL_BASE, PILL_SIZE, PILL_ICON } from "@/components/InfoBlocks";

const CLS = {
  toy: "border-amber-500/50 bg-amber-500/10 text-amber-700 dark:text-amber-300",
  fictional: "border-fuchsia-500/50 bg-fuchsia-500/10 text-fuchsia-700 dark:text-fuchsia-300",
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
