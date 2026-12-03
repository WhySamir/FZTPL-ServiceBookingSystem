import { Link } from "react-router-dom"

import { api } from "../api/endpoints"
import { Alert } from "../components/Alert"
import { Loading } from "../components/Loading"
import { PageHeader } from "../components/PageHeader"
import { StatusBadge } from "../components/StatusBadge"
import { useApiQuery } from "../hooks/useApiQuery"
import { formatDateTime, formatMoney, statusLabel } from "../lib/format"
import { BOOKING_STATUSES } from "../types/models"

export function DashboardPage() {
  const summary = useApiQuery(() => api.bookings.summary(), [])
  const recent = useApiQuery(
    () =>
      api.bookings.list({
        page: 1,
        page_size: 5,
        sort_by: "created_at",
        sort_order: "desc",
      }),
    [],
  )

  return (
    <section>
      <PageHeader
        eyebrow="Customer"
        title="Your dashboard"
        description="A quick look at your bookings and what is coming up next."
        actions={
          <Link className="rounded-xl bg-brand px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-brand-hover focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand" to="/services">
            Book a service
          </Link>
        }
      />

      {summary.error ? (
        <Alert onRetry={summary.reload}>{summary.error}</Alert>
      ) : null}

      {summary.loading && !summary.data ? <Loading label="Loading your summary…" /> : null}

      {summary.data ? (
        <>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
            {BOOKING_STATUSES.map((status) => (
              <div className="flex flex-col gap-2 rounded-2xl border border-line bg-white p-4 shadow-sm" key={status}>
                <span className="text-xs font-bold uppercase tracking-wider text-muted">{statusLabel(status)}</span>
                <strong className="text-3xl font-bold tracking-tight text-ink">
                  {summary.data?.counts[status] ?? 0}
                </strong>
              </div>
            ))}
          </div>

          <section className="mt-5 rounded-2xl border border-line bg-white p-5 shadow-sm sm:p-6">
            <h2 className="mb-4 text-base font-semibold text-ink">Next upcoming booking</h2>
            {summary.data.next_upcoming ? (
              <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                <div>
                  <p className="mb-1 font-semibold text-ink">
                    {summary.data.next_upcoming.service.name}
                  </p>
                  <p className="text-sm text-muted">
                    {formatDateTime(summary.data.next_upcoming.scheduled_at)} ·{" "}
                    {formatMoney(summary.data.next_upcoming.price_at_booking)}
                  </p>
                </div>
                <StatusBadge status={summary.data.next_upcoming.status} />
              </div>
            ) : (
              <p className="text-sm text-muted">
                Nothing scheduled. <Link to="/services">Browse services</Link> to book
                your first slot.
              </p>
            )}
          </section>
        </>
      ) : null}

      <section className="mt-5 rounded-2xl border border-line bg-white p-5 shadow-sm sm:p-6">
        <div className="mb-4 flex items-center justify-between gap-3">
          <h2 className="text-base font-semibold text-ink">Recent bookings</h2>
          <Link className="text-sm font-semibold text-brand hover:text-brand-hover" to="/bookings">View all</Link>
        </div>

        {recent.error ? <Alert onRetry={recent.reload}>{recent.error}</Alert> : null}

        {recent.loading && !recent.data ? <Loading label="Loading bookings…" /> : null}

        {recent.data && recent.data.items.length === 0 ? (
          <p className="text-sm text-muted">No bookings yet.</p>
        ) : null}

        {recent.data && recent.data.items.length > 0 ? (
          <div className="overflow-x-auto rounded-xl border border-line">
            <table className="min-w-full divide-y divide-line text-sm">
              <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wide text-muted">
                <tr>
                  <th className="whitespace-nowrap px-4 py-3 text-left">Service</th>
                  <th className="whitespace-nowrap px-4 py-3 text-left">Scheduled</th>
                  <th className="whitespace-nowrap px-4 py-3 text-left">Price</th>
                  <th className="whitespace-nowrap px-4 py-3 text-left">Status</th>
                </tr>
              </thead>
              <tbody>
                {recent.data.items.map((booking) => (
                  <tr className="border-b border-line last:border-0 hover:bg-slate-50/70" key={booking.id}>
                    <td className="whitespace-nowrap px-4 py-3 font-medium text-ink">{booking.service.name}</td>
                    <td className="whitespace-nowrap px-4 py-3 text-muted">{formatDateTime(booking.scheduled_at)}</td>
                    <td className="whitespace-nowrap px-4 py-3 text-ink">{formatMoney(booking.price_at_booking)}</td>
                    <td className="px-4 py-3">
                      <StatusBadge status={booking.status} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : null}
      </section>
    </section>
  )
}
