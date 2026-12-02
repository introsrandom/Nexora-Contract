import type { ReadyResponse, SystemInfo } from "@nexora/api-client";
import { useQuery } from "@tanstack/react-query";

import { apiGet } from "../../lib/api/client";

export const systemKeys = {
  info: ["system", "info"] as const,
  ready: ["system", "ready"] as const,
};

export function useSystemInfo() {
  return useQuery({
    queryKey: systemKeys.info,
    queryFn: ({ signal }) => apiGet<SystemInfo>("/system/info", signal),
    staleTime: 60_000,
  });
}

export function useReady() {
  return useQuery({
    queryKey: systemKeys.ready,
    queryFn: ({ signal }) => apiGet<ReadyResponse>("/health/ready", signal),
    refetchInterval: 30_000,
    retry: 1,
  });
}
