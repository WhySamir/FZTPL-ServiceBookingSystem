import { NavLink } from "react-router-dom"

const tabClass = ({ isActive }: { isActive: boolean }) =>
  `shrink-0 rounded-lg px-3 py-2 text-sm font-semibold transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand ${
    isActive ? "bg-brand text-white shadow-sm" : "text-muted hover:bg-slate-100 hover:text-ink"
  }`

export function AdminTabs() {
  return (
    <nav className="mb-6 flex w-fit max-w-full gap-1 overflow-x-auto rounded-xl border border-line bg-white p-1.5 shadow-sm" aria-label="Admin sections">
      <NavLink to="/admin" end className={tabClass}>
        Overview
      </NavLink>
      <NavLink to="/admin/services" className={tabClass}>
        Services
      </NavLink>
      <NavLink to="/admin/bookings" className={tabClass}>
        Bookings
      </NavLink>
      <NavLink to="/admin/users" className={tabClass}>
        Users
      </NavLink>
    </nav>
  )
}
