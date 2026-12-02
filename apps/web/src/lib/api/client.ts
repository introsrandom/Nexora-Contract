import type { ProblemDetail } from "@nexora/api-client";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "/api/v1";

export class ApiError extends Error {
  readonly status: number;
  readonly problem: ProblemDetail;

  constructor(status: number, problem: ProblemDetail) {
    super(problem.detail);
    this.name = "ApiError";
    this.status = status;
    this.problem = problem;
  }

  get requestId(): string | undefined {
    return this.problem.request_id ?? undefined;
  }
}

export async function apiGet<T>(path: string, signal?: AbortSignal): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: "GET",
    headers: { Accept: "application/json" },
    signal,
  });

  if (!response.ok) {
    const payload = (await response.json().catch(() => null)) as Partial<ProblemDetail> | null;
    throw new ApiError(response.status, {
      type: payload?.type ?? "about:blank",
      title: payload?.title ?? "Error inesperado",
      status: payload?.status ?? response.status,
      code: payload?.code ?? "INTERNAL_ERROR",
      detail: payload?.detail ?? "No se pudo completar la operación.",
      request_id: payload?.request_id ?? response.headers.get("x-request-id"),
    });
  }

  return (await response.json()) as T;
}
