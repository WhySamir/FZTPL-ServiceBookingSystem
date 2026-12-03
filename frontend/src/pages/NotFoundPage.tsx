import { Link } from "react-router-dom"

export function NotFoundPage() {
  return (
    <section className="mx-auto max-w-2xl rounded-2xl border border-line bg-white px-6 py-10 shadow-sm sm:px-10">
      <p className="mb-2 text-xs font-bold uppercase tracking-[0.16em] text-brand">404</p>
      <h1 className="mb-3 text-3xl font-bold tracking-tight text-ink">Page not found</h1>
      <p className="mb-6 max-w-xl text-base leading-relaxed text-muted">That URL does not match any route in the application.</p>
      <p>
        <Link className="inline-flex rounded-xl bg-brand px-5 py-3 text-sm font-semibold text-white transition hover:bg-brand-hover focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand" to="/services">
          Back to services
        </Link>
      </p>
    </section>
  )
}
