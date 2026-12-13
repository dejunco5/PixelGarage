import { KINDS } from "@/lib/kind";

const CLS = {
  toy: "border-amber-500/50 bg-amber-500/10 text-amber-700 dark:text-amber-300",
  fictional: "border-fuchsia-500/50 bg-fuchsia-500/10 text-fuchsia-700 dark:text-fuchsia-300",
};

// Toy / Fictional labels for a vehicle (renders nothing for ordinary real vehicles).
export default function KindPills({ item, testid = "kind-pills", className = "" }) {
  const ids = [item?.is_toy && "toy", item?.is_fictional && "fictional"].filter(Boolean);
  if (!ids.length) return null;
  return (
    <span className={`inline-flex flex-wrap items-center gap-1.5 ${className}`} data-testid={testid}>
      {KINDS.filter((k) => ids.includes(k.id)).map(({ id, label, Icon }) => (
        <span
          key={id}
          data-testid={`${testid}-${id}`}
          className={`inline-flex items-center gap-1 rounded-full border-2 px-2.5 py-0.5 font-fredoka text-xs font-semibold ${CLS[id]}`}
        >
          <Icon className="h-3.5 w-3.5" /> {label}
        </span>
      ))}
    </span>
  );
}
