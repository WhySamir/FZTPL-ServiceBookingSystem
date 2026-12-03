import type { ReactNode } from "react"

interface AlertProps {
  tone?: "error" | "success" | "info"
  children: ReactNode
  onRetry?: () => void
}

export function Alert({ tone = "error", children, onRetry }: AlertProps) {
  const toneClass = {
    error: "border-red-200 bg-red-50 text-red-800",
    success: "border-green-200 bg-green-50 text-green-800",
    info: "border-blue-200 bg-blue-50 text-blue-800",
  }[tone]

  return (
    <div className={`my-4 flex items-start justify-between gap-4 rounded-xl border px-4 py-3 text-sm ${toneClass}`} role={tone === "error" ? "alert" : "status"}>
      <div className="min-w-0 flex-1">{children}</div>
      {onRetry ? (
        <button type="button" className="shrink-0 rounded-lg border border-current/20 px-3 py-1.5 text-xs font-semibold transition-colors hover:bg-white/60 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand" onClick={onRetry}>
          Try again
        </button>
      ) : null}
    </div>
  )
}
