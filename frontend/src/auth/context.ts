import { createContext, useContext } from "react"

import type { RegisterInput, User } from "../types/models"

export type AuthStatus = "loading" | "authenticated" | "anonymous"

export interface AuthContextValue {
  user: User | null
  status: AuthStatus
  isAdmin: boolean
  login: (email: string, password: string) => Promise<User>
  register: (input: RegisterInput) => Promise<User>
  logout: () => Promise<void>
}

export const AuthContext = createContext<AuthContextValue | null>(null)

export function useAuth(): AuthContextValue {
  const value = useContext(AuthContext)
  if (!value) {
    throw new Error("useAuth must be used inside <AuthProvider>")
  }
  return value
}
