import { useEffect, useState, type FormEvent } from "react"

import { api } from "../api/endpoints"
import { useApiQuery } from "../hooks/useApiQuery"
import { formatDateTime, formatMoney, getErrorMessage } from "../lib/format"
import { PAYMENT_ACCOUNT, paymentQrPayload } from "../lib/payment"
import { DemoQrCode } from "./DemoQrCode"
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
              <div className="flex flex-wrap items-center gap-3 rounded-xl border border-line bg-slate-50 px-3 py-3">
                <DemoQrCode payload={paymentQrPayload(booking.price_at_booking)} size={96} />
                <div className="min-w-0 flex-1 space-y-1 text-xs text-slate-600">
                  <p className="text-[11px] font-semibold uppercase tracking-wide text-muted">
                    Payment QR shown to the customer
                  </p>
                  <p className="font-medium text-ink">
                    {PAYMENT_ACCOUNT.merchant} · {formatMoney(booking.price_at_booking)}
                  </p>
                  <p>
                    {PAYMENT_ACCOUNT.wallet} {PAYMENT_ACCOUNT.walletId} · {PAYMENT_ACCOUNT.bank}{" "}
                    {PAYMENT_ACCOUNT.accountNumber}
                  </p>
                  <p className="text-muted">
                    Compare the amount and receiver on the screenshot with these details.
                  </p>
                </div>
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
            <div className="flex flex-wrap items-center gap-4">
              <DemoQrCode payload={paymentQrPayload(booking.price_at_booking)} size={132} />
              <div className="min-w-0 flex-1 space-y-1.5">
                <span className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-2 py-0.5 text-[11px] font-semibold uppercase tracking-wide text-amber-800">
                  Demo QR
                </span>
                <p className="font-medium">{booking.service.name}</p>
                <dl className="space-y-1 text-xs text-slate-600">
                  <div className="flex flex-wrap items-baseline justify-between gap-x-3">
                    <dt>Amount</dt>
                    <dd className="text-sm font-semibold text-brand">{formatMoney(booking.price_at_booking)}</dd>
                  </div>
                  <div className="flex flex-wrap items-baseline justify-between gap-x-3">
                    <dt>Merchant</dt>
                    <dd className="font-medium text-ink">{PAYMENT_ACCOUNT.merchant}</dd>
                  </div>
                  <div className="flex flex-wrap items-baseline justify-between gap-x-3">
                    <dt>{PAYMENT_ACCOUNT.wallet}</dt>
                    <dd className="font-medium text-ink">{PAYMENT_ACCOUNT.walletId}</dd>
                  </div>
                  <div className="flex flex-wrap items-baseline justify-between gap-x-3">
                    <dt>{PAYMENT_ACCOUNT.bank}</dt>
                    <dd className="font-medium text-ink">{PAYMENT_ACCOUNT.accountNumber}</dd>
                  </div>
                </dl>
              </div>
            </div>
            <p className="mt-3 text-xs leading-relaxed text-slate-600">
              This QR is a placeholder for the demo. Pay the amount to the account above, then
              upload the screenshot of the confirmed payment. An admin will check it and confirm
              your booking.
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
