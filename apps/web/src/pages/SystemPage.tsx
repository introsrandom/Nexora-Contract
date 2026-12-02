import type { CheckResult } from "@nexora/api-client";

import { SectionCard } from "../components/ui/SectionCard";
import { StatusPill, type StatusTone } from "../components/ui/StatusPill";
import { useReady, useSystemInfo } from "../features/system/queries";
import { es } from "../i18n/es";
import { ApiError } from "../lib/api/client";
import { formatBytes } from "../lib/format";

function checkTone(status: CheckResult["status"]): StatusTone {
  if (status === "ok") return "ok";
  if (status === "error") return "error";
  return "muted";
}

export function SystemPage() {
  const info = useSystemInfo();
  const ready = useReady();

  return (
    <div className="space-y-10">
      <header className="max-w-3xl">
        <p className="font-mono text-xs uppercase tracking-[0.24em] text-clay">
          {es.system.eyebrow}
        </p>
        <h1 className="mt-3 font-display text-3xl text-ink sm:text-4xl">{es.system.title}</h1>
        <p className="mt-4 text-base leading-relaxed text-ink-soft">{es.system.lead}</p>
      </header>

      {info.isError ? (
        <SectionCard title={es.system.errorTitle} description={es.system.errorHint}>
          <p className="text-sm text-ink-soft">
            {info.error instanceof ApiError ? info.error.problem.detail : es.system.errorHint}
          </p>
          {info.error instanceof ApiError && info.error.requestId ? (
            <p className="mt-3 font-mono text-xs text-ink-faint">
              request_id: {info.error.requestId}
            </p>
          ) : null}
        </SectionCard>
      ) : null}

      {info.isPending ? (
        <div className="grid gap-4 md:grid-cols-3" aria-label={es.system.loading}>
          {[0, 1, 2].map((item) => (
            <div
              key={item}
              className="h-32 animate-pulse rounded-xl border border-line bg-white/40"
            />
          ))}
        </div>
      ) : null}

      {info.data ? (
        <>
          <div className="grid gap-4 md:grid-cols-3">
            <SectionCard title={es.system.version} className="md:col-span-1">
              <p className="font-mono text-2xl text-ink">{info.data.version}</p>
              <p className="mt-2 text-xs text-ink-faint">
                {es.system.engine}: {info.data.engine_version}
              </p>
            </SectionCard>
            <SectionCard title={es.system.environment} className="md:col-span-1">
              <p className="font-mono text-2xl text-ink">{info.data.environment}</p>
              <p className="mt-2 text-xs text-ink-faint">127.0.0.1 · uso local</p>
            </SectionCard>
            <SectionCard title={es.system.auth} className="md:col-span-1">
              <p className="font-mono text-sm text-ink">{es.system.authNone}</p>
              <p className="mt-2 text-xs text-ink-faint">D-01 · sin cuentas en el MVP</p>
            </SectionCard>
          </div>

          <SectionCard
            title={es.system.apiTitle}
            description={es.system.checks}
            actions={
              ready.data ? (
                <StatusPill
                  tone={ready.data.status === "ok" ? "ok" : "warn"}
                  label={ready.data.status === "ok" ? es.status.ok : es.status.degraded}
                />
              ) : null
            }
          >
            {ready.isPending ? (
              <p className="text-sm text-ink-soft">{es.system.loading}</p>
            ) : null}
            {ready.isError ? (
              <p className="text-sm text-clay">{es.status.offline}</p>
            ) : null}
            {ready.data ? (
              <ul className="divide-y divide-line/70">
                {Object.entries(ready.data.checks).map(([name, check]) => (
                  <li key={name} className="flex flex-wrap items-center justify-between gap-3 py-3">
                    <div>
                      <p className="font-mono text-xs uppercase tracking-wider text-ink">{name}</p>
                      <p className="mt-1 text-sm text-ink-soft">{check.detail}</p>
                    </div>
                    <StatusPill tone={checkTone(check.status)} label={check.status} />
                  </li>
                ))}
              </ul>
            ) : null}
          </SectionCard>

          <div className="grid gap-6 lg:grid-cols-2">
            <SectionCard title={es.system.limitsTitle}>
              <dl className="space-y-3 text-sm">
                <div className="flex items-baseline justify-between gap-4">
                  <dt className="text-ink-soft">{es.system.uploadLimit}</dt>
                  <dd className="font-mono text-ink">
                    {formatBytes(info.data.limits.max_upload_bytes)}
                  </dd>
                </div>
                <div className="flex items-baseline justify-between gap-4">
                  <dt className="text-ink-soft">{es.system.formats}</dt>
                  <dd className="font-mono text-ink">
                    {info.data.limits.allowed_extensions.join(" · ")}
                  </dd>
                </div>
                <div className="flex items-baseline justify-between gap-4">
                  <dt className="text-ink-soft">{es.system.pdfPages}</dt>
                  <dd className="font-mono text-ink">{info.data.limits.max_pdf_pages}</dd>
                </div>
                <div className="flex items-baseline justify-between gap-4">
                  <dt className="text-ink-soft">{es.system.fieldValue}</dt>
                  <dd className="font-mono text-ink">
                    {info.data.limits.max_field_value_chars}
                  </dd>
                </div>
              </dl>
            </SectionCard>

            <SectionCard title={es.system.retentionTitle}>
              <dl className="space-y-3 text-sm">
                {[
                  {
                    label: es.system.original,
                    value: info.data.retention.original_grace_days,
                    unit: es.system.days,
                  },
                  {
                    label: es.system.previews,
                    value: info.data.retention.preview_days,
                    unit: es.system.days,
                  },
                  {
                    label: es.system.temporary,
                    value: info.data.retention.tmp_hours,
                    unit: es.system.hours,
                  },
                  {
                    label: es.system.logs,
                    value: info.data.retention.log_days,
                    unit: es.system.days,
                  },
                  {
                    label: es.system.audit,
                    value: info.data.retention.audit_days,
                    unit: es.system.days,
                  },
                  {
                    label: es.system.backups,
                    value: info.data.retention.backup_days,
                    unit: es.system.days,
                  },
                ].map((row) => (
                  <div key={row.label} className="flex items-baseline justify-between gap-4">
                    <dt className="text-ink-soft">{row.label}</dt>
                    <dd className="font-mono text-ink">
                      {row.value} {row.unit}
                    </dd>
                  </div>
                ))}
              </dl>
            </SectionCard>
          </div>
        </>
      ) : null}
    </div>
  );
}
