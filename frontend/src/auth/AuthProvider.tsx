import { useCallback, useEffect, useMemo, useState, type ReactNode } from "react"

import { setUnauthorizedHandler } from "../api/client"
import { api } from "../api/endpoints"
import type { RegisterInput, User } from "../types/models"
import { AuthContext, type AuthStatus } from "./context"

/**
 * Owns the signed-in user for the whole app.
 *
 * On first load it asks GET /auth/me when a token pair exists, so a page
 * refresh restores the session. A failed refresh or a 401 anywhere clears it.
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
      setUser(null)
      setStatus("anonymous")
    })
    return () => setUnauthorizedHandler(null)
  }, [])

  useEffect(() => {
    let active = true

    api.auth
      .me()
      .then((me) => {
        if (!active) return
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
