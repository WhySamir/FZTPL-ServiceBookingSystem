import { useState, type FormEvent } from "react"
import { Link, useLocation } from "react-router-dom"

import { api } from "../api/endpoints"
import { Alert } from "../components/Alert"
import { EmptyState } from "../components/EmptyState"
import { Loading } from "../components/Loading"
import { PageHeader } from "../components/PageHeader"
import { Pagination } from "../components/Pagination"
import { PaymentProofModal } from "../components/PaymentProofModal"
import { StatusBadge } from "../components/StatusBadge"
import { useApiQuery } from "../hooks/useApiQuery"
import { formatDateTime, formatMoney, getErrorMessage } from "../lib/format"
import { BOOKING_STATUSES, type Booking, type BookingStatus } from "../types/models"

export function MyBookingsPage() {
  const location = useLocation()
  const notice = (location.state as { notice?: string } | null)?.notice

  const [status, setStatus] = useState<BookingStatus | "">("")
  const [dateFrom, setDateFrom] = useState("")
  const [dateTo, setDateTo] = useState("")
  const [page, setPage] = useState(1)
  const [actionError, setActionError] = useState<string | null>(null)
  const [busyId, setBusyId] = useState<string | null>(null)
  const [payFor, setPayFor] = useState<Booking | null>(null)

  const { data, loading, error, reload } = useApiQuery(
    () =>
      api.bookings.list({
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

  async function cancelBooking(id: string) {
    if (!window.confirm("Cancel this booking?")) return

    setBusyId(id)
    setActionError(null)
    try {
      await api.bookings.cancel(id)
      reload()
    } catch (cancelError) {
      setActionError(getErrorMessage(cancelError))
    } finally {
      setBusyId(null)
    }
  }

  function resetFilters() {
    setStatus("")
    setDateFrom("")
    setDateTo("")
    setPage(1)
  }

  return (
    <section>
      <PageHeader
        eyebrow="Customer"
        title="My bookings"
        description="Track every booking and cancel one while it is still upcoming."
        actions={
          <Link className="rounded-xl bg-brand px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-brand-hover focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand" to="/bookings/new">
            New booking
          </Link>
        }
      />

      {notice ? <Alert tone="success">{notice}</Alert> : null}
      {actionError ? <Alert>{actionError}</Alert> : null}
      {error ? <Alert onRetry={reload}>{error}</Alert> : null}

      <form
        className="mb-6 grid gap-3 rounded-2xl border border-line bg-white p-4 shadow-sm sm:grid-cols-2 lg:grid-cols-[repeat(3,minmax(0,1fr))_auto] lg:items-end"
        onSubmit={(event: FormEvent) => {
          event.preventDefault()
          setPage(1)
        }}
      >
        <label className="flex min-w-0 flex-col gap-2 text-sm font-medium text-slate-700">
          <span>Status</span>
          <div className="relative">
            <select
              className="w-full appearance-none rounded-xl border border-line bg-white px-3 py-2.5 pr-10 text-sm text-ink shadow-sm outline-none focus:border-brand focus:ring-4 focus:ring-blue-100"
              value={status}
              onChange={(event) => {
                setStatus(event.target.value as BookingStatus | "")
                setPage(1)
              }}
            >
              <option value="">All statuses</option>
              {BOOKING_STATUSES.map((value) => (
                <option key={value} value={value}>
                  {value.replace(/_/g, " ")}
                </option>
              ))}
            </select>
            <svg
              aria-hidden="true"
              className="pointer-events-none absolute right-4 top-1/2 h-5 w-5 -translate-y-1/2 text-muted"
              fill="none"
              viewBox="0 0 20 20"
            >
              <path
                d="M6 8l4 4 4-4"
                stroke="currentColor"
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth="1.75"
              />
            </svg>
          </div>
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
            <button type="button" className="rounded-xl border border-line bg-white px-4 py-2.5 text-sm font-semibold text-ink transition hover:bg-slate-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand" onClick={resetFilters}>
              Clear
            </button>
          ) : null}
        </div>
      </form>

      {loading && !data ? <Loading label="Loading your bookings…" /> : null}

      {data && data.items.length === 0 ? (
        <EmptyState
          title="No bookings found"
          description="Book a service, or relax the filters above."
          action={
            <Link className="rounded-xl bg-brand px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-brand-hover focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand" to="/services">
              Browse services
            </Link>
          }
        />
      ) : null}

      {data && data.items.length > 0 ? (
        <div className="overflow-x-auto rounded-xl border border-line bg-white shadow-sm">
          <table className="min-w-full divide-y divide-line text-sm">
            <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wide text-muted">
              <tr>
                <th className="whitespace-nowrap px-4 py-3 text-left">Service</th>
                <th className="whitespace-nowrap px-4 py-3 text-left">Scheduled</th>
                <th className="whitespace-nowrap px-4 py-3 text-left">Price</th>
                <th className="whitespace-nowrap px-4 py-3 text-left">Status</th>
                <th className="whitespace-nowrap px-4 py-3 text-left">Actions</th>
              </tr>
            </thead>
            <tbody>
              {data.items.map((booking) => (
                <tr className="border-b border-line last:border-0 hover:bg-slate-50/70" key={booking.id}>
                  <td className="min-w-40 px-4 py-3">
                    <Link className="font-semibold text-brand hover:text-brand-hover" to={`/services/${booking.service.id}`}>
                      {booking.service.name}
                    </Link>
                    {booking.notes ? (
                      <p className="mt-1 max-w-xs truncate text-xs text-muted" title={booking.notes}>{booking.notes}</p>
                    ) : null}
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 text-muted">{formatDateTime(booking.scheduled_at)}</td>
                  <td className="whitespace-nowrap px-4 py-3 font-medium text-ink">{formatMoney(booking.price_at_booking)}</td>
                  <td className="px-4 py-3">
                    <StatusBadge status={booking.status} />
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex flex-wrap items-center gap-2">
                      {booking.has_payment_proof ? (
                        <span className="whitespace-nowrap rounded-lg bg-green-50 px-3 py-1.5 text-xs font-semibold text-green-700 ring-1 ring-inset ring-green-200">
                          Payment sent
                        </span>
                      ) : booking.can_cancel ? (
                        <button
                          type="button"
                          className="whitespace-nowrap rounded-lg bg-brand px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-brand-hover focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand"
                          onClick={() => setPayFor(booking)}
                        >
                          Pay now
                        </button>
                      ) : null}

                      {booking.can_cancel ? (
                        <button
                          type="button"
                          className="whitespace-nowrap rounded-lg border border-red-200 bg-red-50 px-3 py-1.5 text-xs font-semibold text-red-700 transition hover:bg-red-100 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-red-600 disabled:cursor-not-allowed disabled:opacity-50"
                          disabled={busyId === booking.id}
                          onClick={() => cancelBooking(booking.id)}
                        >
                          {busyId === booking.id ? "Cancelling…" : "Cancel"}
                        </button>
                      ) : null}

                      {!booking.has_payment_proof && !booking.can_cancel ? (
                        <span className="text-muted">—</span>
                      ) : null}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}

      {data ? (
        <Pagination page={data.page} pages={data.pages} total={data.total} onChange={setPage} />
      ) : null}

      <PaymentProofModal
        booking={payFor}
        key={payFor?.id ?? "none"}
        mode="pay"
        onClose={() => setPayFor(null)}
        onUploaded={() => {
          setPayFor(null)
          reload()
        }}
      />
    </section>
  )
}
