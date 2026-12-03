import type { Money } from "../types/models"

/**
 * Placeholder receiving account for the demo "Pay now" flow.
 * Swap these values (and the real QR image/merchant payload) before going live.
 */
export const PAYMENT_ACCOUNT = {
  merchant: "FZTPL Service Booking",
  wallet: "eSewa / Khalti ID",
  walletId: "9800000000",
  bank: "Nabil Bank",
  accountNumber: "0123456789012",
} as const

/** Payload encoded into the dummy QR; it only drives the generated pattern. */
export function paymentQrPayload(amount: Money): string {
  return [
    "demo-payment",
    `merchant=${PAYMENT_ACCOUNT.merchant.replace(/\s+/g, "-").toLowerCase()}`,
    `amount=${amount}`,
    `wallet=${PAYMENT_ACCOUNT.walletId}`,
  ].join("&")
}
