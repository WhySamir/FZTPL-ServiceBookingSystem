import { useEffect, useState, type FormEvent } from "react"

import { api } from "../api/endpoints"
import { useApiQuery } from "../hooks/useApiQuery"
import { formatDateTime, formatMoney, getErrorMessage } from "../lib/format"
import type { Booking } from "../types/models"
import { Alert } from "./Alert"
import { Loading } from "./Loading"
import { Modal } from "./Modal"

interface PaymentProofModalProps {
  booking: Booking | null
  /** "pay" lets the customer upload a screenshot; "view" shows the stored one. */
  mode: "pay" | "view"
  onClose: () => void
  onUploaded?: (booking: Booking) => void
}

export function PaymentProofModal({ booking, mode, onClose, onUploaded }: PaymentProofModalProps) {
  const bookingId = booking?.id ?? null

  const [file, setFile] = useState<File | null>(null)
  const [preview, setPreview] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)

  // Only the admin view fetches; the pay mode resolves to null without a request.
  const { data: proof, loading, error: loadError } = useApiQuery(
    () =>
      mode === "view" && bookingId
        ? api.admin.bookings.paymentProof(bookingId)
        : Promise.resolve(null),
    [mode, bookingId],
  )

  useEffect(
    () => () => {
      if (preview) URL.revokeObjectURL(preview)
    },
    [preview],
  )

  if (!booking) return null

  function chooseFile(picked: File | null) {
    if (preview) URL.revokeObjectURL(preview)
    setPreview(picked ? URL.createObjectURL(picked) : null)
    setFile(picked)
    setNotice(null)
  }

  async function upload(event: FormEvent) {
    event.preventDefault()
    if (!booking) return
    if (!file) {
      setError("Choose the screenshot of your payment first.")
      return
    }

    setBusy(true)
    setError(null)
    try {
      const updated = await api.bookings.uploadPaymentProof(booking.id, file)
      chooseFile(null)
      setNotice("Screenshot uploaded. The provider will check your payment.")
      onUploaded?.(updated)
    } catch (uploadError) {
      setError(getErrorMessage(uploadError))
    } finally {
      setBusy(false)
    }
  }

  const message = error ?? loadError

  return (
    <Modal
      open
      title={mode === "pay" ? "Pay now" : "Payment screenshot"}
      onClose={onClose}
      footer={
        mode === "view" ? (
          <button type="button" className="rounded-xl border border-line bg-white px-4 py-2.5 text-sm font-semibold text-ink transition hover:bg-slate-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand" onClick={onClose}>
            Close
          </button>
        ) : null
      }
    >
      {mode === "view" ? (
        <div className="space-y-4">
          {message ? <Alert>{message}</Alert> : null}
          {loading ? <Loading label="Loading screenshot…" /> : null}
          {proof ? (
            <>
              <div className="flex flex-wrap items-center justify-between gap-2 text-sm text-muted">
                <span>
                  {booking.service.name} · <strong className="text-ink">{formatMoney(booking.price_at_booking)}</strong>
                </span>
                <span>Uploaded {formatDateTime(proof.uploaded_at)}</span>
              </div>
              <img
                alt="Customer payment screenshot"
                className="mx-auto max-h-[65vh] w-auto rounded-xl border border-line bg-slate-50 object-contain"
                src={proof.data_url}
              />
              <a
                className="inline-flex text-sm font-semibold text-brand hover:text-brand-hover"
                download={proof.filename}
                href={proof.data_url}
              >
                Download screenshot
              </a>
            </>
          ) : null}
        </div>
      ) : (
        <form className="space-y-4" onSubmit={upload}>
          <div className="rounded-xl border border-blue-100 bg-blue-50 px-4 py-3 text-sm text-slate-700">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="font-medium">{booking.service.name}</span>
              <strong className="text-brand">{formatMoney(booking.price_at_booking)}</strong>
            </div>
            <p className="mt-2 text-xs leading-relaxed text-slate-600">
              Pay this amount to the business account, then upload the screenshot of the
              confirmed payment. An admin will check it and confirm your booking.
            </p>
          </div>

          {message ? <Alert>{message}</Alert> : null}
          {notice ? <Alert tone="success">{notice}</Alert> : null}

          <label className="flex flex-col gap-2 text-sm font-medium text-slate-700">
            <span>Payment screenshot</span>
            <input
              accept="image/png,image/jpeg,image/webp"
              className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-sm text-ink shadow-sm outline-none transition file:mr-3 file:rounded-lg file:border-0 file:bg-slate-100 file:px-3 file:py-1.5 file:text-xs file:font-semibold file:text-ink focus:border-brand focus:ring-4 focus:ring-blue-100"
              type="file"
              onChange={(event) => chooseFile(event.target.files?.[0] ?? null)}
            />
            <small className="text-xs font-normal text-muted">PNG, JPG or WebP, up to 5 MB.</small>
          </label>

          {preview ? (
            <img
              alt="Preview of the selected screenshot"
              className="mx-auto max-h-72 w-auto rounded-xl border border-line object-contain"
              src={preview}
            />
          ) : null}

          <button
            type="submit"
            className="w-full rounded-xl bg-brand px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-brand-hover focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand disabled:cursor-not-allowed disabled:opacity-50"
            disabled={busy}
          >
            {busy ? "Uploading…" : "Upload payment screenshot"}
          </button>
        </form>
      )}
    </Modal>
  )
}
