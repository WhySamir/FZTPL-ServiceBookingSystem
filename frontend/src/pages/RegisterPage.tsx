import { useState, type FormEvent } from "react"
import { Link, Navigate } from "react-router-dom"

import { useAuth } from "../auth/context"
import { Alert } from "../components/Alert"
import { PageHeader } from "../components/PageHeader"
import { getErrorMessage, getFieldErrors } from "../lib/format"

export function RegisterPage() {
  const { user, register } = useAuth()
  const [fullName, setFullName] = useState("")
  const [email, setEmail] = useState("")
  const [password, setPassword] = useState("")
  const [confirmPassword, setConfirmPassword] = useState("")
  const [error, setError] = useState<string | null>(null)
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({})
  const [busy, setBusy] = useState(false)

  if (user) {
    return <Navigate to={user.role === "ADMIN" ? "/admin" : "/dashboard"} replace />
  }

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    setError(null)
    setFieldErrors({})

    if (password !== confirmPassword) {
      setError("The two passwords do not match.")
      return
    }

    setBusy(true)
    try {
      await register({ email: email.trim(), full_name: fullName.trim(), password })
    } catch (registerError) {
      setError(getErrorMessage(registerError))
      setFieldErrors(getFieldErrors(registerError))
    } finally {
      setBusy(false)
    }
  }

  return (
      <section className="mx-auto w-full max-w-[440px] rounded-2xl border border-line bg-white p-5 shadow-sm sm:p-8">
      <PageHeader
        eyebrow="Account"
        title="Create an account"
        description="Registration creates a customer account; admins are provisioned separately."
      />

      <form className="space-y-4" onSubmit={handleSubmit}>
        {error ? <Alert>{error}</Alert> : null}

        <label className="flex flex-col gap-2 text-sm font-medium text-slate-700">
          <span>Full name</span>
          <input
            className="w-full rounded-xl border border-line bg-white px-3.5 py-3 text-sm text-ink shadow-sm outline-none transition focus:border-brand focus:ring-4 focus:ring-blue-100"
            value={fullName}
            onChange={(event) => setFullName(event.target.value)}
            autoComplete="name"
            required
          />
          {fieldErrors.full_name ? (
            <small className="text-xs font-medium text-danger">{fieldErrors.full_name}</small>
          ) : null}
        </label>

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
          {fieldErrors.email ? (
            <small className="text-xs font-medium text-danger">{fieldErrors.email}</small>
          ) : null}
        </label>

        <label className="flex flex-col gap-2 text-sm font-medium text-slate-700">
          <span>Password</span>
          <input
            className="w-full rounded-xl border border-line bg-white px-3.5 py-3 text-sm text-ink shadow-sm outline-none transition focus:border-brand focus:ring-4 focus:ring-blue-100"
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            autoComplete="new-password"
            minLength={8}
            maxLength={72}
            required
          />
          {fieldErrors.password ? (
            <small className="text-xs font-medium text-danger">{fieldErrors.password}</small>
          ) : null}
        </label>

        <label className="flex flex-col gap-2 text-sm font-medium text-slate-700">
          <span>Confirm password</span>
          <input
            className="w-full rounded-xl border border-line bg-white px-3.5 py-3 text-sm text-ink shadow-sm outline-none transition focus:border-brand focus:ring-4 focus:ring-blue-100"
            type="password"
            value={confirmPassword}
            onChange={(event) => setConfirmPassword(event.target.value)}
            autoComplete="new-password"
            required
          />
        </label>

        <button type="submit" className="mt-1 w-full rounded-xl bg-brand px-4 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-brand-hover focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand disabled:cursor-not-allowed disabled:opacity-50" disabled={busy}>
          {busy ? "Creating account…" : "Create account"}
        </button>

        <p className="text-center text-sm text-muted">
          Already registered? <Link className="font-semibold text-brand hover:text-brand-hover" to="/login">Log in</Link>.
        </p>
      </form>
    </section>
  )
}
