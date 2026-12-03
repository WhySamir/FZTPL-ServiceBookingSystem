import { Link } from "react-router-dom"

import { api } from "../api/endpoints"
import { AdminTabs } from "../components/AdminTabs"
import { Alert } from "../components/Alert"
import { Loading } from "../components/Loading"
import { PageHeader } from "../components/PageHeader"
import { StatusBadge } from "../components/StatusBadge"
import { useApiQuery } from "../hooks/useApiQuery"
import { formatDateTime, formatMoney, statusLabel } from "../lib/format"
import { BOOKING_STATUSES } from "../types/models"

export function AdminDashboardPage() {
  const { data, loading, error, reload } = useApiQuery(() => api.admin.stats(), [])

  const totalBookings = data
    ? Object.values(data.status_counts).reduce((sum, count) => sum + count, 0)
    : 0

  return (
    <section>
      <PageHeader
        eyebrow="Admin"
        title="Overview"
        description="Bookings, revenue and the current pipeline."
      />
      <AdminTabs />

      {error ? <Alert onRetry={reload}>{error}</Alert> : null}
      {loading && !data ? <Loading label="Loading dashboard…" /> : null}

      {data ? (
        <>
          <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-5">
            <div className="flex flex-col gap-2 rounded-2xl border border-line bg-white p-4 shadow-sm">
              <span className="text-xs font-bold uppercase tracking-wider text-muted">Total bookings</span>
              <strong className="text-2xl font-bold tracking-tight text-ink">{totalBookings}</strong>
            </div>
            <div className="flex flex-col gap-2 rounded-2xl border border-line bg-white p-4 shadow-sm">
              <span className="text-xs font-bold uppercase tracking-wider text-muted">Completed revenue</span>
              <strong className="text-xl font-bold tracking-tight text-ink">{formatMoney(data.revenue)}</strong>
            </div>
            <div className="flex flex-col gap-2 rounded-2xl border border-line bg-white p-4 shadow-sm">
              <span className="text-xs font-bold uppercase tracking-wider text-muted">Pending pipeline</span>
              <strong className="text-xl font-bold tracking-tight text-ink">
                {formatMoney(data.pipeline_pending)}
              </strong>
            </div>
            <div className="flex flex-col gap-2 rounded-2xl border border-line bg-white p-4 shadow-sm">
              <span className="text-xs font-bold uppercase tracking-wider text-muted">Confirmed pipeline</span>
              <strong className="text-xl font-bold tracking-tight text-ink">
                {formatMoney(data.pipeline_confirmed)}
              </strong>
            </div>
            <div className="flex flex-col gap-2 rounded-2xl border border-line bg-white p-4 shadow-sm">
              <span className="text-xs font-bold uppercase tracking-wider text-muted">In progress pipeline</span>
              <strong className="text-xl font-bold tracking-tight text-ink">
                {formatMoney(data.pipeline_in_progress)}
              </strong>
            </div>
          </div>

          <section className="mt-5 rounded-2xl border border-line bg-white p-5 shadow-sm sm:p-6">
            <h2 className="mb-4 text-base font-semibold text-ink">Bookings by status</h2>
            <div className="grid gap-2 sm:grid-cols-2 xl:grid-cols-5">
              {BOOKING_STATUSES.map((status) => (
                <div className="flex items-center justify-between gap-3 rounded-xl border border-line px-3 py-2.5 text-sm" key={status}>
                  <span className="text-muted">{statusLabel(status)}</span>
                  <strong className="text-ink">{data.status_counts[status] ?? 0}</strong>
                </div>
              ))}
            </div>
          </section>

          <section className="mt-5 rounded-2xl border border-line bg-white p-5 shadow-sm sm:p-6">
            <div className="mb-4 flex items-center justify-between gap-3">
              <h2 className="text-base font-semibold text-ink">Recent bookings</h2>
              <Link className="text-sm font-semibold text-brand hover:text-brand-hover" to="/admin/bookings">Manage bookings</Link>
            </div>

            {data.recent_bookings.length === 0 ? (
              <p className="text-sm text-muted">No bookings yet.</p>
            ) : (
              <div className="overflow-x-auto rounded-xl border border-line">
                <table className="min-w-full divide-y divide-line text-sm">
                  <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wide text-muted">
                    <tr>
                      <th className="whitespace-nowrap px-4 py-3 text-left">Customer</th>
                      <th className="whitespace-nowrap px-4 py-3 text-left">Service</th>
                      <th className="whitespace-nowrap px-4 py-3 text-left">Scheduled</th>
                      <th className="whitespace-nowrap px-4 py-3 text-left">Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.recent_bookings.map((booking) => (
                      <tr className="border-b border-line last:border-0 hover:bg-slate-50/70" key={booking.id}>
                        <td className="whitespace-nowrap px-4 py-3 font-medium text-ink">{booking.customer.full_name}</td>
                        <td className="whitespace-nowrap px-4 py-3 text-ink">{booking.service.name}</td>
                        <td className="whitespace-nowrap px-4 py-3 text-muted">{formatDateTime(booking.scheduled_at)}</td>
                        <td className="px-4 py-3">
                          <StatusBadge status={booking.status} />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </>
      ) : null}
    </section>
  )
}
