import { useQuery, UseQueryOptions } from "@tanstack/react-query";
import { api } from "@/src/api/client";

// Thin wrapper: GET `path` via the shared client, keyed by the path (+ extra key).
export function useApiQuery<T = any>(
  path: string | null,
  options?: Omit<UseQueryOptions<T, any, T, any>, "queryKey" | "queryFn"> & { key?: any[] },
) {
  const { key, ...rest } = options || {};
  return useQuery<T, any>({
    queryKey: key || [path],
    queryFn: () => api.get<T>(path as string),
    enabled: !!path,
    ...rest,
  });
}
