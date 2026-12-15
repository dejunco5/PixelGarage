import { clsx } from "clsx";
import { twMerge } from "tailwind-merge"

export function cn(...inputs) {
  return twMerge(clsx(inputs));
}

// "1 file" / "2 files" (thousands separators included).
export function plural(n, one, many = `${one}s`) {
  const v = Number(n) || 0;
  return `${v.toLocaleString()} ${v === 1 ? one : many}`;
}
