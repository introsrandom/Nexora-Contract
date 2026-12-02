import { cn } from "../../lib/cn";

export type StatusTone = "ok" | "warn" | "error" | "muted";

const toneClasses: Record<StatusTone, string> = {
  ok: "border-pine/25 bg-pine-soft text-pine",
  warn: "border-clay/30 bg-clay-soft text-clay",
  error: "border-clay/40 bg-clay-soft text-clay",
  muted: "border-line bg-paper-deep text-ink-soft",
};

const dotClasses: Record<StatusTone, string> = {
  ok: "bg-pine",
  warn: "bg-clay",
  error: "bg-clay",
  muted: "bg-ink-faint",
};

interface StatusPillProps {
  tone: StatusTone;
  label: string;
  pulse?: boolean;
}

export function StatusPill({ tone, label, pulse = false }: StatusPillProps) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-2 rounded-full border px-3 py-1 text-xs font-medium tracking-wide",
        toneClasses[tone]
      )}
      role="status"
      aria-live="polite"
    >
      <span className="relative flex h-1.5 w-1.5">
        {pulse ? (
          <span
            className={cn(
              "absolute inline-flex h-full w-full animate-ping rounded-full opacity-60",
              dotClasses[tone]
            )}
          />
        ) : null}
        <span className={cn("relative inline-flex h-1.5 w-1.5 rounded-full", dotClasses[tone])} />
      </span>
      {label}
    </span>
  );
}
