import { useState } from "react"

import { api } from "../api/endpoints"
import { useAuth } from "../auth/context"
import { AdminTabs } from "../components/AdminTabs"
import { Alert } from "../components/Alert"
import { EmptyState } from "../components/EmptyState"
import { Loading } from "../components/Loading"
import { PageHeader } from "../components/PageHeader"
import { Pagination } from "../components/Pagination"
import { useApiQuery } from "../hooks/useApiQuery"
import { formatDate, getErrorMessage, roleLabel } from "../lib/format"
import type { Role, User } from "../types/models"

export function AdminUsersPage() {
  const { user: currentUser } = useAuth()
  const [searchInput, setSearchInput] = useState("")
  const [search, setSearch] = useState("")
  const [role, setRole] = useState<Role | "">("")
  const [active, setActive] = useState<"" | "true" | "false">("")
  const [page, setPage] = useState(1)
  const [actionError, setActionError] = useState<string | null>(null)
  const [busyId, setBusyId] = useState<string | null>(null)

  const { data, loading, error, reload } = useApiQuery(
    () =>
      api.admin.users.list({
        page,
        page_size: 10,
        search: search || undefined,
        role,
        is_active: active === "" ? undefined : active === "true",
        sort_by: "created_at",
        sort_order: "desc",
      }),
    [page, search, role, active],
  )

  async function toggleActive(user: User) {
    const next = !user.is_active
    if (!next && !window.confirm(`Deactivate ${user.full_name}?`)) return

    setBusyId(user.id)
    setActionError(null)
    try {
      await api.admin.users.setActive(user.id, next)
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
        title="Manage users"
        description="Search accounts and activate or deactivate a user."
      />
      <AdminTabs />

      {actionError ? <Alert>{actionError}</Alert> : null}
      {error ? <Alert onRetry={reload}>{error}</Alert> : null}

      <form
        className="mb-6 grid gap-3 rounded-2xl border border-line bg-white p-4 shadow-sm sm:grid-cols-2 lg:grid-cols-[minmax(0,1fr)_minmax(150px,0.5fr)_minmax(150px,0.5fr)_auto] lg:items-end"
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
            placeholder="Name or email"
          />
        </label>

        <label className="flex min-w-0 flex-col gap-2 text-sm font-medium text-slate-700">
          <span>Role</span>
          <select
            className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-sm text-ink shadow-sm outline-none focus:border-brand focus:ring-4 focus:ring-blue-100"
            value={role}
            onChange={(event) => {
              setRole(event.target.value as Role | "")
              setPage(1)
            }}
          >
            <option value="">All roles</option>
            <option value="CUSTOMER">Customer</option>
            <option value="ADMIN">Admin</option>
          </select>
        </label>

        <label className="flex min-w-0 flex-col gap-2 text-sm font-medium text-slate-700">
          <span>Active</span>
          <select
            className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-sm text-ink shadow-sm outline-none focus:border-brand focus:ring-4 focus:ring-blue-100"
            value={active}
            onChange={(event) => {
              setActive(event.target.value as "" | "true" | "false")
              setPage(1)
            }}
          >
            <option value="">All</option>
            <option value="true">Active</option>
            <option value="false">Deactivated</option>
          </select>
        </label>

        <div className="flex items-center gap-2 lg:pb-px">
          <button type="submit" className="rounded-xl border border-line bg-white px-4 py-2.5 text-sm font-semibold text-ink transition hover:bg-slate-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand">
            Apply
          </button>
        </div>
      </form>

      {loading && !data ? <Loading label="Loading users…" /> : null}

      {data && data.items.length === 0 ? (
        <EmptyState title="No users found" description="No account matches these filters." />
      ) : null}

      {data && data.items.length > 0 ? (
        <div className="overflow-x-auto rounded-xl border border-line bg-white shadow-sm">
          <table className="min-w-full divide-y divide-line text-sm">
            <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wide text-muted">
              <tr>
              <th className="whitespace-nowrap px-4 py-3 text-left">Name</th>
              <th className="whitespace-nowrap px-4 py-3 text-left">Email</th>
              <th className="whitespace-nowrap px-4 py-3 text-left">Role</th>
              <th className="whitespace-nowrap px-4 py-3 text-left">Joined</th>
              <th className="whitespace-nowrap px-4 py-3 text-left">Status</th>
              <th className="whitespace-nowrap px-4 py-3 text-left">Actions</th>
              </tr>
            </thead>
            <tbody>
              {data.items.map((user) => {
                const isSelf = user.id === currentUser?.id
                return (
                  <tr className="border-b border-line last:border-0 hover:bg-slate-50/70" key={user.id}>
                    <td className="min-w-40 whitespace-nowrap px-4 py-3 font-medium text-ink">{user.full_name}</td>
                    <td className="px-4 py-3 text-muted">{user.email}</td>
                    <td className="whitespace-nowrap px-4 py-3 text-ink">{roleLabel(user.role)}</td>
                    <td className="whitespace-nowrap px-4 py-3 text-muted">{formatDate(user.created_at)}</td>
                    <td className="px-4 py-3">
                      <span
                        className={`inline-flex whitespace-nowrap rounded-full px-2.5 py-1 text-xs font-semibold ring-1 ring-inset ${
                          user.is_active ? "bg-green-100 text-green-800 ring-green-200" : "bg-red-100 text-red-800 ring-red-200"
                        }`}
                      >
                        {user.is_active ? "Active" : "Deactivated"}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <button
                        type="button"
                        className={`whitespace-nowrap rounded-lg border px-3 py-1.5 text-xs font-semibold transition focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand disabled:cursor-not-allowed disabled:opacity-50 ${user.is_active ? "border-red-200 bg-red-50 text-red-700 hover:bg-red-100 focus-visible:outline-red-600" : "border-line bg-white text-ink hover:bg-slate-50"}`}
                        disabled={busyId === user.id || (isSelf && user.is_active)}
                        title={
                          isSelf && user.is_active
                            ? "You cannot deactivate your own account."
                            : undefined
                        }
                        onClick={() => toggleActive(user)}
                      >
                        {busyId === user.id
                          ? "Saving…"
                          : user.is_active
                            ? "Deactivate"
                            : "Activate"}
                      </button>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      ) : null}

      {data ? (
        <Pagination page={data.page} pages={data.pages} total={data.total} onChange={setPage} />
      ) : null}
    </section>
  )
}
