import { useState, type FormEvent } from "react"
import { useNavigate, useSearchParams } from "react-router-dom"

import { api } from "../api/endpoints"
import { Alert } from "../components/Alert"
import { EmptyState } from "../components/EmptyState"
import { Loading } from "../components/Loading"
import { PageHeader } from "../components/PageHeader"
import { PaymentProofModal } from "../components/PaymentProofModal"
import { useApiQuery } from "../hooks/useApiQuery"
import { buildScheduledAt, isSlotInFuture, localDateInputValue, slotOptions } from "../lib/datetime"
import { formatMoney, getErrorMessage, getFieldErrors } from "../lib/format"
import type { Booking } from "../types/models"

const SLOTS = slotOptions()

function tomorrowInputValue(): string {
  return localDateInputValue(new Date(Date.now() + 24 * 60 * 60 * 1000))
}

export function BookingCreatePage() {
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()

  const services = useApiQuery(
    () =>
      api.services.list({
        page: 1,
        page_size: 100,
        sort_by: "name",
        sort_order: "asc",
      }),
    [],
  )

  const [serviceId, setServiceId] = useState(searchParams.get("service") ?? "")
  const [date, setDate] = useState(tomorrowInputValue)
  const [time, setTime] = useState("09:00")
  const [phone, setPhone] = useState("")
  const [notes, setNotes] = useState("")
  const [error, setError] = useState<string | null>(null)
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({})
  const [busy, setBusy] = useState(false)
  // Set once the booking exists, which is what opens the "Pay now" step.
  const [createdBooking, setCreatedBooking] = useState<Booking | null>(null)

  const selected =
    services.data?.items.find((service) => service.id === serviceId) ?? null

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    setError(null)
    setFieldErrors({})

    if (!serviceId) {
      setError("Choose a service first.")
      return
    }

    if (!isSlotInFuture(date, time)) {
      setError("Choose a time in the future.")
      return
    }

    const scheduledAt = buildScheduledAt(date, time)
    if (!scheduledAt) {
      setError("That date and time is not valid.")
      return
    }

    setBusy(true)
    try {
      const booking = await api.bookings.create({
        service_id: serviceId,
        scheduled_at: scheduledAt,
        contact_phone: phone.trim() || undefined,
        notes: notes.trim() || undefined,
      })
      setCreatedBooking(booking)
    } catch (createError) {
      setError(getErrorMessage(createError))
      setFieldErrors(getFieldErrors(createError))
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="mx-auto w-full max-w-[760px]">
      <PageHeader
        eyebrow="Customer"
        title="Book a service"
        description="Slots are 15 minutes apart and must be in the future."
      />

      {services.error ? (
        <Alert onRetry={services.reload}>{services.error}</Alert>
      ) : null}

      {services.loading && !services.data ? <Loading label="Loading services…" /> : null}

      {services.data && services.data.items.length === 0 ? (
        <EmptyState
          title="No bookable services"
          description="An admin has not published any services yet."
        />
      ) : null}

      {services.data && services.data.items.length > 0 ? (
        <form className="space-y-5" onSubmit={handleSubmit}>
          {error ? <Alert>{error}</Alert> : null}

          <label className="flex flex-col gap-2 text-sm font-medium text-slate-700">
            <span>Service</span>
            <select
              className="w-full rounded-xl border border-line bg-white px-3.5 py-3 text-base text-ink shadow-sm outline-none transition focus:border-brand focus:ring-4 focus:ring-blue-100"
              value={serviceId}
              onChange={(event) => setServiceId(event.target.value)}
              required
            >
              <option value="">Choose a service…</option>
              {services.data.items.map((service) => (
                <option key={service.id} value={service.id}>
                  {service.name} — {formatMoney(service.price)} ({service.duration_minutes} min)
                </option>
              ))}
            </select>
            {fieldErrors.service_id ? (
              <small className="text-xs font-medium text-danger">{fieldErrors.service_id}</small>
            ) : null}
          </label>

          <div className="grid gap-4 sm:grid-cols-2">
            <label className="flex flex-col gap-2 text-sm font-medium text-slate-700">
              <span>Date</span>
              <input
                className="w-full rounded-xl border border-line bg-white px-3.5 py-3 text-base text-ink shadow-sm outline-none transition focus:border-brand focus:ring-4 focus:ring-blue-100"
                type="date"
                value={date}
                min={localDateInputValue()}
                onChange={(event) => setDate(event.target.value)}
                required
              />
            </label>

            <label className="flex flex-col gap-2 text-sm font-medium text-slate-700">
              <span>Time</span>
              <select className="w-full rounded-xl border border-line bg-white px-3.5 py-3 text-base text-ink shadow-sm outline-none transition focus:border-brand focus:ring-4 focus:ring-blue-100" value={time} onChange={(event) => setTime(event.target.value)}>
                {SLOTS.map((slot) => (
                  <option key={slot} value={slot}>
                    {slot}
                  </option>
                ))}
              </select>
            </label>
          </div>

          {fieldErrors.scheduled_at ? (
            <small className="text-xs font-medium text-danger">{fieldErrors.scheduled_at}</small>
          ) : null}

          <label className="flex flex-col gap-2 text-sm font-medium text-slate-700">
            <span>Contact phone (optional)</span>
            <input
              className="w-full rounded-xl border border-line bg-white px-3.5 py-3 text-base text-ink shadow-sm outline-none transition placeholder:text-slate-400 focus:border-brand focus:ring-4 focus:ring-blue-100"
              type="tel"
              value={phone}
              onChange={(event) => setPhone(event.target.value)}
              placeholder="+1 555 0100"
              maxLength={32}
            />
            {fieldErrors.contact_phone ? (
              <small className="text-xs font-medium text-danger">{fieldErrors.contact_phone}</small>
            ) : null}
          </label>

          <label className="flex flex-col gap-2 text-sm font-medium text-slate-700">
            <span>Notes (optional)</span>
            <textarea
              className="w-full resize-y rounded-xl border border-line bg-white px-3.5 py-3 text-base text-ink shadow-sm outline-none transition placeholder:text-slate-400 focus:border-brand focus:ring-4 focus:ring-blue-100"
              value={notes}
              onChange={(event) => setNotes(event.target.value)}
              rows={3}
              maxLength={1000}
              placeholder="Anything the provider should know?"
            />
            {fieldErrors.notes ? (
              <small className="text-xs font-medium text-danger">{fieldErrors.notes}</small>
            ) : null}
          </label>

          {selected ? (
            <div className="flex items-center justify-between gap-4 rounded-xl border border-blue-100 bg-blue-50 px-4 py-3 text-sm text-slate-700">
              <span className="font-medium">{selected.name}</span>
              <strong className="text-brand">{formatMoney(selected.price)}</strong>
            </div>
          ) : null}

          <button type="submit" className="w-full rounded-xl bg-brand px-4 py-3 text-base font-semibold text-white shadow-sm transition hover:bg-brand-hover focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand disabled:cursor-not-allowed disabled:opacity-50" disabled={busy}>
            {busy ? "Booking…" : "Confirm booking"}
          </button>
        </form>
      ) : null}

      <PaymentProofModal
        booking={createdBooking}
        key={createdBooking?.id ?? "none"}
        mode="pay"
        onClose={() => {
          const name = createdBooking?.service.name ?? selected?.name ?? "the service"
          navigate("/bookings", {
            state: { notice: `Booking for ${name} created. You can pay from My bookings.` },
          })
        }}
        onUploaded={() =>
          navigate("/bookings", {
            state: { notice: "Booking created and payment screenshot sent." },
          })
        }
      />
    </section>
  )
}
