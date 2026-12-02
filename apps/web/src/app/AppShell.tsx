import { NavLink, Outlet } from "react-router-dom";

import { SystemStatus } from "../components/system/SystemStatus";
import { es } from "../i18n/es";
import { cn } from "../lib/cn";

const navLinkClass = ({ isActive }: { isActive: boolean }) =>
  cn(
    "border-b-2 px-1 py-2 text-sm transition-colors",
    isActive
      ? "border-clay text-ink"
      : "border-transparent text-ink-soft hover:border-line-strong hover:text-ink"
  );

export function AppShell() {
  return (
    <div className="flex min-h-screen flex-col">
      <header className="sticky top-0 z-10 border-b border-line/80 bg-paper/95 backdrop-blur-sm">
        <div className="mx-auto flex w-full max-w-6xl flex-wrap items-center gap-x-8 gap-y-3 px-6 py-4">
          <NavLink to="/" className="flex items-baseline gap-2" aria-label="NEXORA Contract, inicio">
            <span className="font-display text-lg tracking-[0.22em] text-ink">
              {es.brand.name}
            </span>
            <span className="text-[0.65rem] uppercase tracking-[0.3em] text-ink-soft">
              {es.brand.product}
            </span>
          </NavLink>

          <nav aria-label={es.nav.aria} className="flex items-center gap-5">
            <NavLink to="/" end className={navLinkClass}>
              {es.nav.home}
            </NavLink>
            <NavLink to="/sistema" className={navLinkClass}>
              {es.nav.system}
            </NavLink>
          </nav>

          <div className="ml-auto">
            <SystemStatus />
          </div>
        </div>
      </header>

      <main className="mx-auto w-full max-w-6xl flex-1 px-6 py-12 sm:py-16">
        <Outlet />
      </main>

      <footer className="border-t border-line/80">
        <div className="mx-auto flex w-full max-w-6xl flex-wrap items-center justify-between gap-3 px-6 py-5 text-xs text-ink-faint">
          <span>{es.footer.phase}</span>
          <span>{es.footer.privacy}</span>
        </div>
      </footer>
    </div>
  );
}
