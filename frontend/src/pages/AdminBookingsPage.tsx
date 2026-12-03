import { useState } from "react"

import { api } from "../api/endpoints"
import { AdminTabs } from "../components/AdminTabs"
import { Alert } from "../components/Alert"
import { EmptyState } from "../components/EmptyState"
import { Loading } from "../components/Loading"
import { PageHeader } from "../components/PageHeader"
import { Pagination } from "../components/Pagination"
import { PaymentProofModal } from "../components/PaymentProofModal"
import { StatusBadge } from "../components/StatusBadge"
import { useApiQuery } from "../hooks/useApiQuery"
import { formatDateTime, formatMoney, getErrorMessage, statusLabel } from "../lib/format"
import { BOOKING_STATUSES, type Booking, type BookingStatus } from "../types/models"

export function AdminBookingsPage() {
  const [status, setStatus] = useState<BookingStatus | "">("")
  const [dateFrom, setDateFrom] = useState("")
  const [dateTo, setDateTo] = useState("")
  const [page, setPage] = useState(1)
  const [actionError, setActionError] = useState<string | null>(null)
  const [busyId, setBusyId] = useState<string | null>(null)
  const [viewProofFor, setViewProofFor] = useState<Booking | null>(null)

  const { data, loading, error, reload } = useApiQuery(
    () =>
      api.admin.bookings.list({
        page,
        page_size: 10,
        status,
        date_from: dateFrom || undefined,
        date_to: dateTo || undefined,
        sort_by: "scheduled_at",
        sort_order: "desc",
      }),
    [page, status, dateFrom, dateTo],
  )

  async function changeStatus(id: string, target: BookingStatus) {
    if (target === "CANCELLED" && !window.confirm("Cancel this booking?")) return

    setBusyId(id)
    setActionError(null)
    try {
      await api.admin.bookings.setStatus(id, target)
      reload()
    } catch (changeError) {
      setActionError(getErrorMessage(changeError))
    } finally {
      setBusyId(null)
    }
  }

  return (
    <section>
      <PageHeader
        eyebrow="Admin"
        title="Manage bookings"
        description="Move bookings through the allowed status transitions."
      />
      <AdminTabs />

      {actionError ? <Alert>{actionError}</Alert> : null}
      {error ? <Alert onRetry={reload}>{error}</Alert> : null}

      <form
        className="mb-6 grid gap-3 rounded-2xl border border-line bg-white p-4 shadow-sm sm:grid-cols-2 lg:grid-cols-[repeat(3,minmax(0,1fr))_auto] lg:items-end"
        onSubmit={(event) => {
          event.preventDefault()
          setPage(1)
        }}
      >
        <label className="flex min-w-0 flex-col gap-2 text-sm font-medium text-slate-700">
          <span>Status</span>
          <select
            className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-sm text-ink shadow-sm outline-none focus:border-brand focus:ring-4 focus:ring-blue-100"
            value={status}
            onChange={(event) => {
              setStatus(event.target.value as BookingStatus | "")
              setPage(1)
            }}
          >
            <option value="">All statuses</option>
            {BOOKING_STATUSES.map((value) => (
              <option key={value} value={value}>
                {statusLabel(value)}
              </option>
            ))}
          </select>
        </label>

        <label className="flex min-w-0 flex-col gap-2 text-sm font-medium text-slate-700">
          <span>From</span>
          <input
            className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-sm text-ink shadow-sm outline-none focus:border-brand focus:ring-4 focus:ring-blue-100"
            type="date"
            value={dateFrom}
            onChange={(event) => {
              setDateFrom(event.target.value)
              setPage(1)
            }}
          />
        </label>

        <label className="flex min-w-0 flex-col gap-2 text-sm font-medium text-slate-700">
          <span>To</span>
          <input
            className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-sm text-ink shadow-sm outline-none focus:border-brand focus:ring-4 focus:ring-blue-100"
            type="date"
            value={dateTo}
            onChange={(event) => {
              setDateTo(event.target.value)
              setPage(1)
            }}
          />
        </label>

        <div className="flex items-center gap-2 lg:pb-px">
          <button type="submit" className="rounded-xl border border-line bg-white px-4 py-2.5 text-sm font-semibold text-ink transition hover:bg-slate-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand">
            Apply
          </button>
          {status || dateFrom || dateTo ? (
            <button
              type="button"
              className="rounded-xl border border-line bg-white px-4 py-2.5 text-sm font-semibold text-ink transition hover:bg-slate-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand"
              onClick={() => {
                setStatus("")
                setDateFrom("")
                setDateTo("")
                setPage(1)
              }}
            >
              Clear
            </button>
          ) : null}
        </div>
      </form>

      {loading && !data ? <Loading label="Loading bookings…" /> : null}

      {data && data.items.length === 0 ? (
        <EmptyState
          title="No bookings found"
          description="No booking matches these filters."
        />
      ) : null}

      {data && data.items.length > 0 ? (
        <div className="overflow-x-auto rounded-xl border border-line bg-white shadow-sm">
          <table className="min-w-full divide-y divide-line text-sm">
            <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wide text-muted">
              <tr>
                <th className="whitespace-nowrap px-4 py-3 text-left">Customer</th>
                <th className="whitespace-nowrap px-4 py-3 text-left">Service</th>
                <th className="whitespace-nowrap px-4 py-3 text-left">Scheduled</th>
                <th className="whitespace-nowrap px-4 py-3 text-left">Price</th>
                <th className="whitespace-nowrap px-4 py-3 text-left">Payment</th>
                <th className="whitespace-nowrap px-4 py-3 text-left">Status</th>
                <th className="whitespace-nowrap px-4 py-3 text-left">Next action</th>
              </tr>
            </thead>
            <tbody>
              {data.items.map((booking) => {
                const targets = booking.allowed_next_statuses ?? []
                return (
                  <tr className="border-b border-line last:border-0 hover:bg-slate-50/70" key={booking.id}>
                    <td className="min-w-44 px-4 py-3">
                      <strong className="whitespace-nowrap font-semibold text-ink">{booking.customer.full_name}</strong>
                      <p className="mt-1 max-w-xs truncate text-xs text-muted" title={booking.customer.email}>{booking.customer.email}</p>
                    </td>
                    <td className="whitespace-nowrap px-4 py-3 text-ink">{booking.service.name}</td>
                    <td className="whitespace-nowrap px-4 py-3 text-muted">{formatDateTime(booking.scheduled_at)}</td>
                    <td className="whitespace-nowrap px-4 py-3 text-ink">{formatMoney(booking.price_at_booking)}</td>
                    <td className="whitespace-nowrap px-4 py-3">
                      {booking.has_payment_proof ? (
                        <button
                          type="button"
                          className="rounded-lg border border-line bg-white px-3 py-1.5 text-xs font-semibold text-ink transition hover:bg-slate-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand"
                          onClick={() => setViewProofFor(booking)}
                        >
                          View proof
                        </button>
                      ) : (
                        <span className="text-muted">Not uploaded</span>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge status={booking.status} />
                    </td>
                    <td className="px-4 py-3">
                      {targets.length === 0 ? (
                        <span className="text-muted">—</span>
                      ) : (
                        <div className="flex flex-wrap gap-2">
                          {targets.map((target) => (
                            <button
                              key={target}
                              type="button"
                              className={`whitespace-nowrap rounded-lg border px-3 py-1.5 text-xs font-semibold transition focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand disabled:cursor-not-allowed disabled:opacity-50 ${target === "CANCELLED" ? "border-red-200 bg-red-50 text-red-700 hover:bg-red-100 focus-visible:outline-red-600" : "border-line bg-white text-ink hover:bg-slate-50"}`}
                              disabled={busyId === booking.id}
                              onClick={() => changeStatus(booking.id, target)}
                            >
                              {statusLabel(target)}
                            </button>
                          ))}
                        </div>
                      )}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      ) : null}

      {data ? (
        <Pagination page={data.page} pages={data.pages} total={data.total} onChange={setPage} />
      ) : null}

      <PaymentProofModal
        booking={viewProofFor}
        key={viewProofFor?.id ?? "none"}
        mode="view"
        onClose={() => setViewProofFor(null)}
      />
    </section>
  )
}
