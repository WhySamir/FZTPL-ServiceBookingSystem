import { useState, type FormEvent } from "react"
import { Link, Navigate, useLocation } from "react-router-dom"

import { useAuth } from "../auth/context"
import { Alert } from "../components/Alert"
import { PageHeader } from "../components/PageHeader"
import { getErrorMessage } from "../lib/format"

export function LoginPage() {
  const { user, login } = useAuth()
  const location = useLocation()
  const [email, setEmail] = useState("")
  const [password, setPassword] = useState("")
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const from = (location.state as { from?: string } | null)?.from
  const target = from ?? (user?.role === "ADMIN" ? "/admin" : "/dashboard")

  if (user) {
    return <Navigate to={target} replace />
  }

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    setBusy(true)
    setError(null)

    try {
      await login(email.trim(), password)
    } catch (loginError) {
      setError(getErrorMessage(loginError))
    } finally {
      setBusy(false)
    }
  }

  return (
      <section className="mx-auto w-full max-w-[440px] rounded-2xl border border-line bg-white p-5 shadow-sm sm:p-8">
      <PageHeader
        eyebrow="Account"
        title="Log in"
        description="Use your email and password to continue."
      />

      <form className="space-y-5" onSubmit={handleSubmit}>
        {error ? <Alert>{error}</Alert> : null}

        <label className="flex flex-col gap-2 text-sm font-medium text-slate-700">
          <span>Email</span>
          <input
            className="w-full rounded-xl border border-line bg-white px-3.5 py-3 text-sm text-ink shadow-sm outline-none transition focus:border-brand focus:ring-4 focus:ring-blue-100"
            type="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            autoComplete="email"
            required
          />
        </label>

        <label className="flex flex-col gap-2 text-sm font-medium text-slate-700">
          <span>Password</span>
          <input
            className="w-full rounded-xl border border-line bg-white px-3.5 py-3 text-sm text-ink shadow-sm outline-none transition focus:border-brand focus:ring-4 focus:ring-blue-100"
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            autoComplete="current-password"
            required
          />
        </label>

        <button type="submit" className="w-full rounded-xl bg-brand px-4 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-brand-hover focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand disabled:cursor-not-allowed disabled:opacity-50" disabled={busy}>
          {busy ? "Signing in…" : "Log in"}
        </button>

        <p className="text-center text-sm text-muted">
          No account? <Link className="font-semibold text-brand hover:text-brand-hover" to="/register">Create a customer account</Link>.
        </p>
      </form>

      <div className="mt-6 border-t border-line pt-5">
        <h2 className="mb-2 text-sm font-semibold text-ink">Demo accounts</h2>
        <p className="mb-1.5 text-xs leading-relaxed text-muted">
          Customer: <code className="rounded bg-slate-100 px-1.5 py-0.5 text-[0.7rem] text-slate-700">customer@example.com</code> / <code className="rounded bg-slate-100 px-1.5 py-0.5 text-[0.7rem] text-slate-700">Customer123!</code>
        </p>
        <p className="mb-1.5 text-xs leading-relaxed text-muted">
          Admin: <code className="rounded bg-slate-100 px-1.5 py-0.5 text-[0.7rem] text-slate-700">admin@example.com</code> / <code className="rounded bg-slate-100 px-1.5 py-0.5 text-[0.7rem] text-slate-700">Admin123!</code>
        </p>
        <p className="mt-2 text-xs leading-relaxed text-muted">Available only when the backend demo seed has been run.</p>
      </div>
    </section>
  )
}
