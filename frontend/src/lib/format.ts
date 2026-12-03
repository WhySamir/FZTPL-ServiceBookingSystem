import { ApiError } from "../api/client"
import type { BookingStatus, Role } from "../types/models"

/** Prices are Nepalese rupees, shown as `Rs 1,500.00` with local grouping. */
const currency = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "NPR",
  currencyDisplay: "narrowSymbol",
})

/** Prices are decimal strings from the API, so never do float maths on them here. */
export function formatMoney(value: string | number): string {
  const amount = typeof value === "number" ? value : Number.parseFloat(value)
  return currency.format(Number.isFinite(amount) ? amount : 0)
}

export function formatDateTime(value: string): string {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return "—"
  return date.toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" })
}

export function formatDate(value: string): string {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return "—"
  return date.toLocaleDateString(undefined, { dateStyle: "medium" })
}

export function statusLabel(status: BookingStatus): string {
  return status
    .toLowerCase()
    .replace(/_/g, " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase())
}

export function roleLabel(role: Role): string {
  return role === "ADMIN" ? "Admin" : "Customer"
}

export function getErrorMessage(error: unknown): string {
  if (error instanceof ApiError) return error.message
  if (error instanceof Error) return error.message
  return "Something went wrong. Please try again."
}

/** Map backend field errors onto form inputs. */
export function getFieldErrors(error: unknown): Record<string, string> {
  if (!(error instanceof ApiError)) return {}
  return Object.fromEntries(error.fields.map((field) => [field.field, field.message]))
}
