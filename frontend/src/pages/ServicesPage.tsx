import { useState, type FormEvent } from "react"
import { Link } from "react-router-dom"

import { api } from "../api/endpoints"
import { Alert } from "../components/Alert"
import { EmptyState } from "../components/EmptyState"
import { Loading } from "../components/Loading"
import { PageHeader } from "../components/PageHeader"
import { Pagination } from "../components/Pagination"
import { useApiQuery } from "../hooks/useApiQuery"
import { formatMoney } from "../lib/format"

const PAGE_SIZE = 9

type SortBy = "name" | "price" | "created_at"
type SortOrder = "asc" | "desc"

export function ServicesPage() {
  const [searchInput, setSearchInput] = useState("")
  const [search, setSearch] = useState("")
  const [minPrice, setMinPrice] = useState("")
  const [maxPrice, setMaxPrice] = useState("")
  const [sort, setSort] = useState("name:asc")
  const [page, setPage] = useState(1)

  const [sortBy, sortOrder] = sort.split(":") as [SortBy, SortOrder]

  const { data, loading, error, reload } = useApiQuery(
    () =>
      api.services.list({
        page,
        page_size: PAGE_SIZE,
        search: search || undefined,
        min_price: minPrice || undefined,
        max_price: maxPrice || undefined,
        sort_by: sortBy,
        sort_order: sortOrder,
      }),
    [page, search, minPrice, maxPrice, sort],
  )

  function applyFilters(event: FormEvent) {
    event.preventDefault()
    setPage(1)
    setSearch(searchInput.trim())
    setMinPrice(minPrice.trim())
    setMaxPrice(maxPrice.trim())
  }

  function resetFilters() {
    setSearchInput("")
    setSearch("")
    setMinPrice("")
    setMaxPrice("")
    setSort("name:asc")
    setPage(1)
  }

  const hasFilters = Boolean(search || minPrice || maxPrice)

  return (
    <section>
      <PageHeader
        eyebrow="Catalogue"
        title="Browse services"
        description="Pick a service, choose a slot, and book it in a few clicks."
      />

      <form className="mb-6 grid gap-3 rounded-2xl border border-line bg-white p-4 shadow-sm sm:grid-cols-2 xl:grid-cols-[minmax(0,1.5fr)_minmax(120px,0.65fr)_minmax(120px,0.65fr)_minmax(170px,0.8fr)_auto] xl:items-end" onSubmit={applyFilters}>
        <label className="flex min-w-0 flex-col gap-2 text-sm font-medium text-slate-700">
          <span>Search</span>
          <input
            className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-sm text-ink shadow-sm outline-none transition placeholder:text-slate-400 focus:border-brand focus:ring-4 focus:ring-blue-100"
            type="search"
            value={searchInput}
            onChange={(event) => setSearchInput(event.target.value)}
            placeholder="Cleaning, plumbing, painting…"
          />
        </label>

        <label className="flex min-w-0 flex-col gap-2 text-sm font-medium text-slate-700">
          <span>Min price</span>
          <input
            className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-sm text-ink shadow-sm outline-none transition placeholder:text-slate-400 focus:border-brand focus:ring-4 focus:ring-blue-100"
            type="number"
            min="0"
            step="0.01"
            value={minPrice}
            onChange={(event) => setMinPrice(event.target.value)}
            placeholder="0"
          />
        </label>

        <label className="flex min-w-0 flex-col gap-2 text-sm font-medium text-slate-700">
          <span>Max price</span>
          <input
            className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-sm text-ink shadow-sm outline-none transition placeholder:text-slate-400 focus:border-brand focus:ring-4 focus:ring-blue-100"
            type="number"
            min="0"
            step="0.01"
            value={maxPrice}
            onChange={(event) => setMaxPrice(event.target.value)}
            placeholder="500"
          />
        </label>

        <label className="flex min-w-0 flex-col gap-2 text-sm font-medium text-slate-700">
          <span>Sort</span>
          <select className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-sm text-ink shadow-sm outline-none transition focus:border-brand focus:ring-4 focus:ring-blue-100" value={sort} onChange={(event) => setSort(event.target.value)}>
            <option value="name:asc">Name A–Z</option>
            <option value="price:asc">Price: low to high</option>
            <option value="price:desc">Price: high to low</option>
            <option value="created_at:desc">Newest first</option>
          </select>
        </label>

        <div className="flex items-center gap-2 xl:pb-px">
          <button type="submit" className="rounded-xl bg-brand px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-brand-hover focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand">
            Apply
          </button>
          {hasFilters || sort !== "name:asc" ? (
            <button type="button" className="rounded-xl border border-line bg-white px-4 py-2.5 text-sm font-semibold text-ink transition hover:bg-slate-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand" onClick={resetFilters}>
              Clear
            </button>
          ) : null}
        </div>
      </form>

      {error ? (
        <Alert onRetry={reload}>{error}</Alert>
      ) : null}

      {loading && !data ? <Loading label="Loading services…" /> : null}

      {data && data.items.length === 0 ? (
        <EmptyState
          title="No services matched"
          description="Try a broader search or clear the filters."
          action={
            <button type="button" className="rounded-xl border border-line bg-white px-4 py-2.5 text-sm font-semibold text-ink transition hover:bg-slate-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand" onClick={resetFilters}>
              Clear filters
            </button>
          }
        />
      ) : null}

      {data && data.items.length > 0 ? (
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {data.items.map((service) => (
            <article className="flex h-full flex-col gap-3 rounded-2xl border border-line bg-white p-5 shadow-sm transition hover:-translate-y-0.5 hover:shadow-md motion-reduce:transform-none" key={service.id}>
              <div className="flex items-start justify-between gap-3">
                <h2 className="text-base font-semibold leading-snug text-ink">{service.name}</h2>
                <span className="whitespace-nowrap text-sm font-bold text-brand">{formatMoney(service.price)}</span>
              </div>
              <p className="flex-1 text-sm leading-relaxed text-muted">
                {service.description || "No description provided."}
              </p>
              <p className="text-xs font-semibold text-slate-500">{service.duration_minutes} minutes</p>
              <Link className="mt-1 self-start rounded-xl bg-brand px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-brand-hover focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand" to={`/services/${service.id}`}>
                View details
              </Link>
            </article>
          ))}
        </div>
      ) : null}

      {data ? (
        <Pagination page={data.page} pages={data.pages} total={data.total} onChange={setPage} />
      ) : null}
    </section>
  )
}
