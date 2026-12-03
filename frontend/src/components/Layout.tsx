import { useState } from "react"
import { NavLink, Outlet, useNavigate } from "react-router-dom"

import { API_URL } from "../api/client"
import { useAuth } from "../auth/context"
import { Alert } from "./Alert"
import { useApiHealth } from "../hooks/useApiHealth"
import { getErrorMessage } from "../lib/format"

const navLinkClass = ({ isActive }: { isActive: boolean }) =>
  `shrink-0 whitespace-nowrap rounded-lg px-3 py-2 text-sm font-semibold transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand ${
    isActive ? "bg-blue-50 text-brand" : "text-muted hover:bg-slate-100 hover:text-ink"
  }`

const healthLabel = {
  checking: "checking…",
  online: "connected",
  offline: "offline",
} as const

/**
 * Shared shell: header navigation, routed page content, and a footer that
 * shows whether the API configured in VITE_API_URL is reachable.
 */
export function Layout() {
  const { user, logout } = useAuth()
  const health = useApiHealth()
  const navigate = useNavigate()
  const [loggingOut, setLoggingOut] = useState(false)
  const [logoutError, setLogoutError] = useState<string | null>(null)

  async function handleLogout() {
    setLoggingOut(true)
    setLogoutError(null)
    try {
      await logout()
      navigate("/services")
    } catch (error) {
      setLogoutError(getErrorMessage(error))
    } finally {
      setLoggingOut(false)
    }
  }

  const firstName = user?.full_name?.split(" ")[0] ?? user?.email

  return (
    <div className="flex min-h-screen flex-col bg-canvas text-ink">
      <header className="sticky top-0 z-10 border-b border-line/80 bg-white/90 backdrop-blur-md">
        <div className="mx-auto grid w-full max-w-7xl grid-cols-[auto_minmax(0,1fr)_auto] items-center gap-5 px-4 py-3 sm:px-6 lg:px-8 max-[720px]:grid-cols-[minmax(0,1fr)_auto] max-[720px]:gap-x-3 max-[720px]:gap-y-2">
          <NavLink
            to="/services"
            className="whitespace-nowrap text-lg font-extrabold tracking-tight text-ink focus-visible:rounded focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-brand"
          >
            Service<span className="text-brand">Booking</span>
          </NavLink>

          <nav
            className="flex min-w-0 items-center justify-self-center gap-1 max-[720px]:col-span-2 max-[720px]:row-start-2 max-[720px]:w-full max-[720px]:justify-self-stretch max-[720px]:overflow-x-auto max-[720px]:overscroll-x-contain"
            aria-label="Main navigation"
          >
            <NavLink to="/services" className={navLinkClass}>
              Services
            </NavLink>

            {user?.role === "CUSTOMER" ? (
              <>
                <NavLink to="/dashboard" className={navLinkClass}>
                  Dashboard
                </NavLink>
                <NavLink to="/bookings" className={navLinkClass}>
                  My bookings
                </NavLink>
              </>
            ) : null}

            {user?.role === "ADMIN" ? (
              <NavLink to="/admin" className={navLinkClass}>
                Admin
              </NavLink>
            ) : null}
          </nav>

          {user ? (
            <div className="col-start-3 flex min-w-0 items-center justify-self-end gap-2 max-[720px]:col-start-2 max-[720px]:row-start-1">
              <span className="max-w-28 truncate text-xs font-medium text-muted sm:max-w-44 sm:text-sm max-[360px]:hidden" title={user.email}>
                {firstName} · {user.role === "ADMIN" ? "Admin" : "Customer"}
              </span>
              <button
                type="button"
                className="rounded-lg border border-line bg-white px-2.5 py-1.5 text-xs font-semibold text-ink transition-colors hover:border-slate-300 hover:bg-slate-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand disabled:cursor-not-allowed disabled:opacity-50 sm:px-3 sm:text-sm"
                onClick={handleLogout}
                disabled={loggingOut}
              >
                {loggingOut ? "Signing out…" : "Log out"}
              </button>
            </div>
          ) : (
            <nav className="col-start-3 flex items-center justify-self-end gap-1 max-[720px]:col-start-2 max-[720px]:row-start-1" aria-label="Account">
              <NavLink to="/login" className={navLinkClass}>
                Log in
              </NavLink>
              <NavLink
                to="/register"
                className="rounded-lg bg-brand px-3 py-2 text-sm font-semibold text-white transition-colors hover:bg-brand-hover focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand"
              >
                Sign up
              </NavLink>
            </nav>
          )}
        </div>
      </header>

      {logoutError ? (
        <div className="mx-auto w-full max-w-7xl px-4 pt-3 sm:px-6 lg:px-8">
          <Alert onRetry={handleLogout}>{logoutError}</Alert>
        </div>
      ) : null}

      <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-8 sm:px-6 sm:py-10 lg:px-8">
        <Outlet />
      </main>

      <footer className="mx-auto flex w-full max-w-7xl flex-wrap items-center justify-between gap-2 border-t border-line px-4 py-4 text-xs text-muted sm:px-6 sm:text-sm lg:px-8">
        <span>Service Booking System</span>
        <span className="inline-flex min-w-0 items-center gap-2" title={API_URL || "same-origin"}>
          <span
            aria-hidden="true"
            className={`h-2 w-2 shrink-0 rounded-full ${
              health === "online" ? "bg-success" : health === "offline" ? "bg-danger" : "bg-slate-400"
            }`}
          />
          <span className="truncate">API {API_URL || "same-origin"} · {healthLabel[health]}</span>
        </span>
      </footer>
    </div>
  )
}
