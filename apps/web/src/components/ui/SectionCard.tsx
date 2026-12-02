import type { ReactNode } from "react";

import { cn } from "../../lib/cn";

interface SectionCardProps {
  title: string;
  description?: string;
  children: ReactNode;
  className?: string;
  actions?: ReactNode;
}

export function SectionCard({
  title,
  description,
  children,
  className,
  actions,
}: SectionCardProps) {
  return (
    <section
      className={cn("rounded-xl border border-line bg-white/55 p-6 shadow-[0_1px_0_rgb(255_255_255/70%)_inset]", className)}
    >
      <div className="mb-5 flex items-start justify-between gap-4">
        <div>
          <h2 className="font-display text-lg text-ink">{title}</h2>
          {description ? <p className="mt-1 text-sm text-ink-soft">{description}</p> : null}
        </div>
        {actions}
      </div>
      {children}
    </section>
  );
}
