interface PaginationProps {
  page: number
  pages: number
  total: number
  onChange: (page: number) => void
}

export function Pagination({ page, pages, total, onChange }: PaginationProps) {
  if (pages <= 1) {
    return (
      <p className="mt-5 text-center text-sm text-muted">
        {total} result{total === 1 ? "" : "s"}
      </p>
    )
  }

  return (
    <nav className="mt-6 flex flex-wrap items-center justify-center gap-3 text-sm text-muted sm:gap-4" aria-label="Pagination">
      <button
        type="button"
        className="rounded-lg border border-line bg-white px-3 py-2 text-xs font-semibold text-ink transition-colors hover:bg-slate-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand disabled:cursor-not-allowed disabled:opacity-45"
        disabled={page <= 1}
        onClick={() => onChange(page - 1)}
      >
        Previous
      </button>
      <span className="px-1 text-center font-medium">
        Page {page} of {pages} · {total} results
      </span>
      <button
        type="button"
        className="rounded-lg border border-line bg-white px-3 py-2 text-xs font-semibold text-ink transition-colors hover:bg-slate-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand disabled:cursor-not-allowed disabled:opacity-45"
        disabled={page >= pages}
        onClick={() => onChange(page + 1)}
      >
        Next
      </button>
    </nav>
  )
}
