import { Link } from "react-router-dom";

import { es } from "../i18n/es";

export function HomePage() {
  return (
    <div className="space-y-14">
      <section className="max-w-3xl">
        <p className="font-mono text-xs uppercase tracking-[0.24em] text-clay">{es.home.eyebrow}</p>
        <h1 className="mt-4 text-balance font-display text-4xl leading-[1.08] text-ink sm:text-5xl">
          {es.home.title}
        </h1>
        <p className="mt-5 max-w-2xl text-base leading-relaxed text-ink-soft sm:text-lg">
          {es.home.lead}
        </p>
        <div className="mt-8 flex flex-wrap items-center gap-4">
          <Link
            to="/sistema"
            className="inline-flex items-center gap-2 rounded-md bg-pine px-5 py-2.5 text-sm font-medium text-paper transition-colors hover:bg-ink focus-visible:outline-clay"
          >
            {es.home.cta}
            <span aria-hidden="true">→</span>
          </Link>
          <a
            href="/api/docs"
            className="text-sm text-ink-soft underline decoration-line-strong decoration-1 underline-offset-4 transition-colors hover:text-ink"
          >
            {es.home.docs}
          </a>
        </div>
        <p className="mt-5 text-xs text-ink-faint">{es.home.note}</p>
      </section>

      <section aria-labelledby="principios" className="grid gap-4 md:grid-cols-3">
        <h2 id="principios" className="sr-only">
          Principios
        </h2>
        {es.home.principles.map((principle, index) => (
          <article
            key={principle.title}
            className="rounded-xl border border-line bg-white/50 p-6"
          >
            <span className="font-mono text-xs text-clay">0{index + 1}</span>
            <h3 className="mt-3 font-display text-lg text-ink">{principle.title}</h3>
            <p className="mt-2 text-sm leading-relaxed text-ink-soft">{principle.body}</p>
          </article>
        ))}
      </section>

      <section
        aria-labelledby="verificado"
        className="rounded-xl border border-line bg-paper-deep/60 p-6 sm:p-8"
      >
        <h2 id="verificado" className="font-display text-lg text-ink">
          {es.home.readyTitle}
        </h2>
        <ul className="mt-5 grid gap-3 sm:grid-cols-2">
          {es.home.ready.map((item) => (
            <li key={item} className="flex items-start gap-3 text-sm text-ink-soft">
              <span
                aria-hidden="true"
                className="mt-0.5 flex h-4 w-4 shrink-0 items-center justify-center rounded-full border border-pine/30 bg-pine-soft text-[0.6rem] text-pine"
              >
                ✓
              </span>
              {item}
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
