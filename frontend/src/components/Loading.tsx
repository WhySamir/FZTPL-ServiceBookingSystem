export function Loading({ label = "Loading…" }: { label?: string }) {
  return (
    <p className="my-6 inline-flex items-center gap-3 text-sm font-medium text-muted" role="status">
      <span aria-hidden="true" className="h-4 w-4 animate-spin rounded-full border-2 border-brand/25 border-t-brand motion-reduce:animate-none" />
      <span>{label}</span>
    </p>
  )
}
