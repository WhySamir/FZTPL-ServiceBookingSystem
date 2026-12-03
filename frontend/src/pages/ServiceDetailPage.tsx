import { Link, useParams } from "react-router-dom"

import { api } from "../api/endpoints"
import { Alert } from "../components/Alert"
import { Loading } from "../components/Loading"
import { PageHeader } from "../components/PageHeader"
import { useAuth } from "../auth/context"
import { useApiQuery } from "../hooks/useApiQuery"
import { formatMoney } from "../lib/format"

export function ServiceDetailPage() {
  const { id } = useParams<{ id: string }>()
  const { user } = useAuth()

  const { data: service, loading, error, reload } = useApiQuery(() => {
    if (!id) return Promise.reject(new Error("Missing service id."))
    return api.services.get(id)
  }, [id])

  if (loading && !service) return <Loading label="Loading service…" />

  if (error) {
    return (
      <section className="mx-auto max-w-4xl">
        <PageHeader eyebrow="Catalogue" title="Service unavailable" />
        <Alert onRetry={reload}>{error}</Alert>
        <p>
          <Link className="inline-flex rounded-xl border border-line bg-white px-4 py-2.5 text-sm font-semibold text-ink transition hover:bg-slate-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand" to="/services">
            Back to services
          </Link>
        </p>
      </section>
    )
  }

  if (!service) return null

  return (
    <section className="mx-auto max-w-4xl">
      <p className="mb-5 text-sm font-medium text-muted">
        <Link className="transition hover:text-brand" to="/services">← All services</Link>
      </p>

      <PageHeader
        eyebrow="Catalogue"
        title={service.name}
        description={service.description || "No description provided."}
        actions={<span className="text-xl font-bold tracking-tight text-brand sm:text-2xl">{formatMoney(service.price)}</span>}
      />

      <div className="grid gap-4 sm:grid-cols-3">
        <div className="rounded-2xl border border-line bg-white p-5 shadow-sm">
          <h2 className="mb-2 text-xs font-bold uppercase tracking-wider text-muted">Duration</h2>
          <p className="text-base font-semibold text-ink">{service.duration_minutes} minutes</p>
        </div>
        <div className="rounded-2xl border border-line bg-white p-5 shadow-sm">
          <h2 className="mb-2 text-xs font-bold uppercase tracking-wider text-muted">Status</h2>
          <p className="text-base font-semibold text-ink">{service.is_available ? "Available to book" : "Currently unavailable"}</p>
        </div>
        <div className="rounded-2xl border border-line bg-white p-5 shadow-sm">
          <h2 className="mb-2 text-xs font-bold uppercase tracking-wider text-muted">Price at booking</h2>
          <p className="text-base font-semibold text-ink">{formatMoney(service.price)}</p>
        </div>
      </div>

      <div className="mt-7">
        {user?.role === "CUSTOMER" ? (
          <Link
            className="inline-flex rounded-xl bg-brand px-5 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-brand-hover focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand"
            to={`/bookings/new?service=${service.id}`}
          >
            Book this service
          </Link>
        ) : user ? (
          <p className="text-sm text-muted">You are signed in as an admin. Use a customer account to book.</p>
        ) : (
          <Link
            className="inline-flex rounded-xl bg-brand px-5 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-brand-hover focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand"
            to="/login"
            state={{ from: `/services/${service.id}` }}
          >
            Log in to book
          </Link>
        )}
      </div>
    </section>
  )
}
