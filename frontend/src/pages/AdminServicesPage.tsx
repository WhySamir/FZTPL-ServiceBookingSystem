import { useState, type FormEvent } from "react"

import { api } from "../api/endpoints"
import { AdminTabs } from "../components/AdminTabs"
import { Alert } from "../components/Alert"
import { EmptyState } from "../components/EmptyState"
import { Loading } from "../components/Loading"
import { Modal } from "../components/Modal"
import { PageHeader } from "../components/PageHeader"
import { Pagination } from "../components/Pagination"
import { useApiQuery } from "../hooks/useApiQuery"
import { formatMoney, getErrorMessage, getFieldErrors } from "../lib/format"
import type { Service, ServiceInput } from "../types/models"

interface ServiceForm {
  name: string
  description: string
  price: string
  duration: string
  isAvailable: boolean
}

const EMPTY_FORM: ServiceForm = {
  name: "",
  description: "",
  price: "",
  duration: "60",
  isAvailable: true,
}

export function AdminServicesPage() {
  const [searchInput, setSearchInput] = useState("")
  const [search, setSearch] = useState("")
  const [availability, setAvailability] = useState<"" | "true" | "false">("")
  const [page, setPage] = useState(1)

  const [modalOpen, setModalOpen] = useState(false)
  const [editing, setEditing] = useState<Service | null>(null)
  const [form, setForm] = useState<ServiceForm>(EMPTY_FORM)
  const [formError, setFormError] = useState<string | null>(null)
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({})
  const [saving, setSaving] = useState(false)

  const [actionError, setActionError] = useState<string | null>(null)
  const [busyId, setBusyId] = useState<string | null>(null)

  const { data, loading, error, reload } = useApiQuery(
    () =>
      api.admin.services.list({
        page,
        page_size: 10,
        search: search || undefined,
        is_available: availability === "" ? undefined : availability === "true",
        sort_by: "name",
        sort_order: "asc",
      }),
    [page, search, availability],
  )

  function openCreate() {
    setEditing(null)
    setForm(EMPTY_FORM)
    setFormError(null)
    setFieldErrors({})
    setModalOpen(true)
  }

  function openEdit(service: Service) {
    setEditing(service)
    setForm({
      name: service.name,
      description: service.description,
      price: service.price,
      duration: String(service.duration_minutes),
      isAvailable: service.is_available,
    })
    setFormError(null)
    setFieldErrors({})
    setModalOpen(true)
  }

  function closeModal() {
    if (saving) return
    setModalOpen(false)
  }

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    setFormError(null)
    setFieldErrors({})

    const duration = Number(form.duration)
    const price = form.price.trim()

    if (!form.name.trim()) {
      setFormError("Name is required.")
      return
    }
    if (!price || Number.isNaN(Number(price)) || Number(price) < 0) {
      setFormError("Price must be a number greater than or equal to 0.")
      return
    }
    if (!Number.isInteger(duration) || duration <= 0 || duration > 1440) {
      setFormError("Duration must be a whole number between 1 and 1440 minutes.")
      return
    }

    const payload: ServiceInput = {
      name: form.name.trim(),
      description: form.description.trim(),
      price,
      duration_minutes: duration,
      is_available: form.isAvailable,
    }

    setSaving(true)
    try {
      if (editing) {
        await api.admin.services.update(editing.id, payload)
      } else {
        await api.admin.services.create(payload)
      }
      setModalOpen(false)
      reload()
    } catch (submitError) {
      setFormError(getErrorMessage(submitError))
      setFieldErrors(getFieldErrors(submitError))
    } finally {
      setSaving(false)
    }
  }

  async function toggleAvailability(service: Service) {
    const next = !service.is_available
    const verb = next ? "reactivate" : "deactivate"
    if (!window.confirm(`Are you sure you want to ${verb} “${service.name}”?`)) return

    setBusyId(service.id)
    setActionError(null)
    try {
      if (next) {
        await api.admin.services.update(service.id, { is_available: true })
      } else {
        await api.admin.services.deactivate(service.id)
      }
      reload()
    } catch (toggleError) {
      setActionError(getErrorMessage(toggleError))
    } finally {
      setBusyId(null)
    }
  }

  return (
    <section>
      <PageHeader
        eyebrow="Admin"
        title="Manage services"
        description="Create services, edit their details, and control what customers can book."
        actions={
          <button type="button" className="rounded-xl bg-brand px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-brand-hover focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand" onClick={openCreate}>
            New service
          </button>
        }
      />
      <AdminTabs />

      {actionError ? <Alert>{actionError}</Alert> : null}
      {error ? <Alert onRetry={reload}>{error}</Alert> : null}

      <form
        className="mb-6 grid gap-3 rounded-2xl border border-line bg-white p-4 shadow-sm sm:grid-cols-[minmax(0,1fr)_minmax(170px,0.5fr)_auto] sm:items-end"
        onSubmit={(event) => {
          event.preventDefault()
          setPage(1)
          setSearch(searchInput.trim())
        }}
      >
        <label className="flex min-w-0 flex-col gap-2 text-sm font-medium text-slate-700">
          <span>Search</span>
          <input
            className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-sm text-ink shadow-sm outline-none placeholder:text-slate-400 focus:border-brand focus:ring-4 focus:ring-blue-100"
            type="search"
            value={searchInput}
            onChange={(event) => setSearchInput(event.target.value)}
            placeholder="Service name"
          />
        </label>

        <label className="flex min-w-0 flex-col gap-2 text-sm font-medium text-slate-700">
          <span>Availability</span>
          <select
            className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-sm text-ink shadow-sm outline-none focus:border-brand focus:ring-4 focus:ring-blue-100"
            value={availability}
            onChange={(event) => {
              setAvailability(event.target.value as "" | "true" | "false")
              setPage(1)
            }}
          >
            <option value="">All</option>
            <option value="true">Available</option>
            <option value="false">Inactive</option>
          </select>
        </label>

        <div className="flex items-center gap-2 sm:pb-px">
          <button type="submit" className="rounded-xl border border-line bg-white px-4 py-2.5 text-sm font-semibold text-ink transition hover:bg-slate-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand">
            Apply
          </button>
        </div>
      </form>

      {loading && !data ? <Loading label="Loading services…" /> : null}

      {data && data.items.length === 0 ? (
        <EmptyState
          title="No services found"
          description="Create the first service or clear the filters."
          action={
            <button type="button" className="rounded-xl bg-brand px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-brand-hover focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand" onClick={openCreate}>
              New service
            </button>
          }
        />
      ) : null}

      {data && data.items.length > 0 ? (
        <div className="overflow-x-auto rounded-xl border border-line bg-white shadow-sm">
          <table className="min-w-full divide-y divide-line text-sm">
            <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wide text-muted">
              <tr>
              <th className="whitespace-nowrap px-4 py-3 text-left">Name</th>
              <th className="whitespace-nowrap px-4 py-3 text-left">Price</th>
              <th className="whitespace-nowrap px-4 py-3 text-left">Duration</th>
              <th className="whitespace-nowrap px-4 py-3 text-left">Status</th>
              <th className="whitespace-nowrap px-4 py-3 text-left">Actions</th>
              </tr>
            </thead>
            <tbody>
              {data.items.map((service) => (
                <tr className="border-b border-line last:border-0 hover:bg-slate-50/70" key={service.id}>
                  <td className="min-w-52 px-4 py-3">
                    <strong className="font-semibold text-ink">{service.name}</strong>
                    {service.description ? (
                      <p className="mt-1 max-w-sm truncate text-xs text-muted" title={service.description}>{service.description}</p>
                    ) : null}
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 text-ink">{formatMoney(service.price)}</td>
                  <td className="whitespace-nowrap px-4 py-3 text-muted">{service.duration_minutes} min</td>
                  <td className="px-4 py-3">
                    <span
                      className={`inline-flex whitespace-nowrap rounded-full px-2.5 py-1 text-xs font-semibold ring-1 ring-inset ${
                        service.is_available
                          ? "bg-green-100 text-green-800 ring-green-200"
                          : "bg-red-100 text-red-800 ring-red-200"
                      }`}
                    >
                      {service.is_available ? "Available" : "Inactive"}
                    </span>
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex flex-wrap gap-2">
                      <button
                        type="button"
                        className="whitespace-nowrap rounded-lg border border-line bg-white px-3 py-1.5 text-xs font-semibold text-ink transition hover:bg-slate-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand"
                        onClick={() => openEdit(service)}
                      >
                        Edit
                      </button>
                      <button
                        type="button"
                        className={`whitespace-nowrap rounded-lg border px-3 py-1.5 text-xs font-semibold transition focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand disabled:cursor-not-allowed disabled:opacity-50 ${service.is_available ? "border-red-200 bg-red-50 text-red-700 hover:bg-red-100 focus-visible:outline-red-600" : "border-line bg-white text-ink hover:bg-slate-50"}`}
                        disabled={busyId === service.id}
                        onClick={() => toggleAvailability(service)}
                      >
                        {busyId === service.id
                          ? "Saving…"
                          : service.is_available
                            ? "Deactivate"
                            : "Reactivate"}
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}

      {data ? (
        <Pagination page={data.page} pages={data.pages} total={data.total} onChange={setPage} />
      ) : null}

      <Modal
        open={modalOpen}
        title={editing ? "Edit service" : "New service"}
        onClose={closeModal}
        footer={
          <>
            <button type="button" className="rounded-xl border border-line bg-white px-4 py-2.5 text-sm font-semibold text-ink transition hover:bg-slate-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand disabled:cursor-not-allowed disabled:opacity-50" onClick={closeModal} disabled={saving}>
              Cancel
            </button>
            <button
              type="submit"
              form="service-form"
              className="rounded-xl bg-brand px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-brand-hover focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand disabled:cursor-not-allowed disabled:opacity-50"
              disabled={saving}
            >
              {saving ? "Saving…" : "Save service"}
            </button>
          </>
        }
      >
        <form id="service-form" className="space-y-4" onSubmit={handleSubmit}>
          {formError ? <Alert>{formError}</Alert> : null}

          <label className="flex flex-col gap-2 text-sm font-medium text-slate-700">
            <span>Name</span>
            <input
              className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-sm text-ink shadow-sm outline-none focus:border-brand focus:ring-4 focus:ring-blue-100"
              value={form.name}
              onChange={(event) => setForm({ ...form, name: event.target.value })}
              maxLength={150}
              required
            />
            {fieldErrors.name ? (
              <small className="text-xs font-medium text-danger">{fieldErrors.name}</small>
            ) : null}
          </label>

          <label className="flex flex-col gap-2 text-sm font-medium text-slate-700">
            <span>Description</span>
            <textarea
              className="w-full resize-y rounded-xl border border-line bg-white px-3 py-2.5 text-sm text-ink shadow-sm outline-none focus:border-brand focus:ring-4 focus:ring-blue-100"
              value={form.description}
              onChange={(event) => setForm({ ...form, description: event.target.value })}
              rows={3}
              maxLength={2000}
            />
            {fieldErrors.description ? (
              <small className="text-xs font-medium text-danger">{fieldErrors.description}</small>
            ) : null}
          </label>

          <div className="grid gap-4 sm:grid-cols-2">
            <label className="flex flex-col gap-2 text-sm font-medium text-slate-700">
              <span>Price (USD)</span>
              <input
                className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-sm text-ink shadow-sm outline-none focus:border-brand focus:ring-4 focus:ring-blue-100"
                type="number"
                min="0"
                step="0.01"
                value={form.price}
                onChange={(event) => setForm({ ...form, price: event.target.value })}
                required
              />
              {fieldErrors.price ? (
                <small className="text-xs font-medium text-danger">{fieldErrors.price}</small>
              ) : null}
            </label>

            <label className="flex flex-col gap-2 text-sm font-medium text-slate-700">
              <span>Duration (minutes)</span>
              <input
                className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-sm text-ink shadow-sm outline-none focus:border-brand focus:ring-4 focus:ring-blue-100"
                type="number"
                min="1"
                max="1440"
                step="1"
                value={form.duration}
                onChange={(event) => setForm({ ...form, duration: event.target.value })}
                required
              />
              {fieldErrors.duration_minutes ? (
                <small className="text-xs font-medium text-danger">{fieldErrors.duration_minutes}</small>
              ) : null}
            </label>
          </div>

          <label className="flex items-center gap-2.5 text-sm font-medium text-slate-700">
            <input
              className="h-4 w-4 rounded border-line text-brand focus:ring-brand"
              type="checkbox"
              checked={form.isAvailable}
              onChange={(event) =>
                setForm({ ...form, isAvailable: event.target.checked })
              }
            />
            <span>Available for new bookings</span>
          </label>
        </form>
      </Modal>
    </section>
  )
}
