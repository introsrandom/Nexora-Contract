/**
 * Tipos generados desde `apps/api/openapi.json` con openapi-typescript.
 * No editar `schema.d.ts` a mano: se regenera con `npm run generate`.
 */

export type { components, operations, paths } from "./schema";

import type { components } from "./schema";

export type ProblemDetail = components["schemas"]["ProblemDetail"];
export type HealthResponse = components["schemas"]["HealthResponse"];
export type ReadyResponse = components["schemas"]["ReadyResponse"];
export type CheckResult = components["schemas"]["CheckResult"];
export type SystemInfo = components["schemas"]["SystemInfo"];
export type LimitsInfo = components["schemas"]["LimitsInfo"];
export type RetentionInfo = components["schemas"]["RetentionInfo"];
