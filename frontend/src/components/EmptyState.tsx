import type { ReactNode } from "react"

interface EmptyStateProps {
  title: string
  description?: string
  action?: ReactNode
}

export function EmptyState({ title, description, action }: EmptyStateProps) {
  return (
    <div className="my-6 rounded-2xl border border-dashed border-line bg-white px-5 py-12 text-center shadow-sm sm:px-8">
      <h2 className="mb-2 text-lg font-semibold text-ink">{title}</h2>
      {description ? <p className="mx-auto max-w-lg text-sm leading-relaxed text-muted">{description}</p> : null}
      {action ? <div className="mt-5">{action}</div> : null}
    </div>
  )
}
