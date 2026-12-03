import { statusLabel } from "../lib/format"
import type { BookingStatus } from "../types/models"

export function StatusBadge({ status }: { status: BookingStatus }) {
  const statusClass: Record<BookingStatus, string> = {
    PENDING: "bg-amber-100 text-amber-800 ring-amber-200",
    CONFIRMED: "bg-blue-100 text-blue-800 ring-blue-200",
    IN_PROGRESS: "bg-violet-100 text-violet-800 ring-violet-200",
    COMPLETED: "bg-green-100 text-green-800 ring-green-200",
    CANCELLED: "bg-red-100 text-red-800 ring-red-200",
  }

  return (
    <span className={`inline-flex whitespace-nowrap rounded-full px-2.5 py-1 text-xs font-semibold ring-1 ring-inset ${statusClass[status]}`}>
      {statusLabel(status)}
    </span>
  )
}
