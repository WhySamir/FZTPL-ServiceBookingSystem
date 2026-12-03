import { useCallback, useEffect, useMemo, useState, type ReactNode } from "react"

import { setUnauthorizedHandler } from "../api/client"
import { api } from "../api/endpoints"
import type { RegisterInput, User } from "../types/models"
import { AuthContext, type AuthStatus } from "./context"

const SESSION_HINT_KEY = "svc.session"

/**
 * Whether this browser has signed in before.
 *
 * Both auth cookies are HttpOnly, so the app cannot inspect them. This readable
 * hint keeps a signed-out visitor from probing GET /auth/me (401) and then
 * POST /auth/refresh (401) on every page load. A stale hint is harmless: the
 * 401 clears it.
 */
function readSessionHint(): boolean {
  try {
    return localStorage.getItem(SESSION_HINT_KEY) === "1"
  } catch {
    // Storage is unavailable: probe the API instead of assuming signed out.
    return true
  }
}

function writeSessionHint(active: boolean): void {
  try {
    if (active) localStorage.setItem(SESSION_HINT_KEY, "1")
    else localStorage.removeItem(SESSION_HINT_KEY)
  } catch {
    // Cookie authentication does not depend on browser storage.
  }
}

/**
 * Owns the signed-in user for the whole app.
 *
 * On first load it asks GET /auth/me when this browser has signed in before, so
 * a page refresh restores the session. A failed refresh or a 401 anywhere
 * clears it.
 */
export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [status, setStatus] = useState<AuthStatus>("loading")

  // The API client cannot import React state, so it calls this callback when a
  // session is no longer valid.
  useEffect(() => {
    try {
      localStorage.removeItem("svc.tokens")
    } catch {
      // Cookie authentication does not depend on browser storage.
    }

    setUnauthorizedHandler(() => {
      writeSessionHint(false)
      setUser(null)
      setStatus("anonymous")
    })
    return () => setUnauthorizedHandler(null)
  }, [])

  useEffect(() => {
    let active = true

    // Never signed in here: skip the probe and the refresh round-trip its 401
    // would trigger, so a signed-out visitor makes no auth requests at all.
    if (!readSessionHint()) {
      setStatus("anonymous")
      return
    }

    api.auth
      .me()
      .then((me) => {
        if (!active) return
        writeSessionHint(true)
        setUser(me)
        setStatus("authenticated")
      })
      .catch(() => {
        if (!active) return
        setUser(null)
        setStatus("anonymous")
      })

    return () => {
      active = false
    }
  }, [])

  const login = useCallback(async (email: string, password: string) => {
    const signedInUser = await api.auth.login(email, password)
    writeSessionHint(true)
    setUser(signedInUser)
    setStatus("authenticated")
    return signedInUser
  }, [])

  const register = useCallback(
    async (input: RegisterInput) => {
      await api.auth.register(input)
      return login(input.email, input.password)
    },
    [login],
  )

  const logout = useCallback(async () => {
    await api.auth.logout()
    writeSessionHint(false)
    setUser(null)
    setStatus("anonymous")
  }, [])

  const value = useMemo(
    () => ({
      user,
      status,
      isAdmin: user?.role === "ADMIN",
      login,
      register,
      logout,
    }),
    [user, status, login, register, logout],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
