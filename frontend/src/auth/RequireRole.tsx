import type { ReactNode } from "react"
import { Navigate, useLocation } from "react-router-dom"

import type { Role } from "../types/models"
import { useAuth } from "./context"

interface RequireRoleProps {
  role: Role
  children: ReactNode
}

/**
 * Route guard for one role.
 *
 * - anonymous visitors go to /login and come back to the requested URL
 * - the wrong role is sent to its own home page instead of seeing a dead end
 */
export function RequireRole({ role, children }: RequireRoleProps) {
  const { user, status } = useAuth()
  const location = useLocation()

  if (status === "loading") {
    return <p className="my-6 text-sm font-medium text-muted">Checking your session…</p>
  }

  if (!user) {
    return (
      <Navigate
        to="/login"
        replace
        state={{ from: `${location.pathname}${location.search}` }}
      />
    )
  }

  if (user.role !== role) {
    return <Navigate to={user.role === "ADMIN" ? "/admin" : "/dashboard"} replace />
  }

  return <>{children}</>
}
