/**
 * One place that knows where the backend lives and how to call it.
 *
 * Responsibilities:
 * - base URL from VITE_API_URL, defaulting to same-origin requests
 * - JSON / form-encoded bodies
 * - send browser cookies to the API
 * - refresh once on a 401 and retry the original request
 * - single-flight refresh so parallel 401s do not rotate the token twice
 */

const configuredUrl = import.meta.env.VITE_API_URL ?? ""

/**
 * Backend origin without a trailing slash, e.g. http://localhost:8000.
 *
 * An empty string means "same origin": the Vite dev server proxies `/api` and
 * `/health` to the backend locally, and `vercel.json` rewrites them to Render
 * in production. Same-origin requests keep the auth cookies first-party.
 */
export const API_URL = configuredUrl.replace(/\/+$/, "")

/** Path prefix every JSON endpoint is mounted under. */
export const API_PREFIX = "/api/v1"

export class ApiError extends Error {
  readonly status: number
  readonly code: string
  readonly fields: Array<{ field: string; message: string }>

  constructor(
    status: number,
    code: string,
    message: string,
    fields: Array<{ field: string; message: string }> = [],
  ) {
    super(message)
    this.name = "ApiError"
    this.status = status
    this.code = code
    this.fields = fields
  }
}

interface ErrorPayload {
  error?: {
    code?: string
    message?: string
    fields?: Array<{ field: string; message: string }>
  }
}

interface RequestOptions {
  method?: "GET" | "POST" | "PATCH" | "DELETE"
  /** JSON body, URLSearchParams for the form-encoded login endpoint, or FormData for uploads. */
  body?: unknown
  signal?: AbortSignal
  /** Set false for login/register/refresh/logout, which must not trigger a refresh. */
  auth?: boolean
}

type UnauthorizedHandler = (message: string) => void
let unauthorizedHandler: UnauthorizedHandler | null = null

/** Registered by AuthProvider so a dead session clears the UI state. */
export function setUnauthorizedHandler(handler: UnauthorizedHandler | null): void {
  unauthorizedHandler = handler
}

let refreshPromise: Promise<boolean> | null = null

/**
 * Ask the backend to rotate the HttpOnly refresh cookie.
 *
 * Returns false when the refresh failed. Concurrent callers share one request,
 * because the backend treats reuse of a rotated refresh token as a leaked
 * session and revokes the whole family.
 */
export function refreshSession(): Promise<boolean> {
  if (refreshPromise) return refreshPromise

  refreshPromise = (async () => {
    try {
      const response = await send(`${API_PREFIX}/auth/refresh`, { method: "POST", auth: false })
      return response.ok
    } catch {
      return false
    }
  })().finally(() => {
    refreshPromise = null
  })

  return refreshPromise
}

async function send(
  path: string,
  options: RequestOptions,
): Promise<Response> {
  const headers: Record<string, string> = { Accept: "application/json" }
  let body: string | FormData | undefined

  if (options.body instanceof FormData) {
    // The browser adds the multipart boundary, so no Content-Type here.
    body = options.body
  } else if (options.body instanceof URLSearchParams) {
    headers["Content-Type"] = "application/x-www-form-urlencoded"
    body = options.body.toString()
  } else if (options.body !== undefined) {
    headers["Content-Type"] = "application/json"
    body = JSON.stringify(options.body)
  }

  try {
    return await fetch(`${API_URL}${path}`, {
      method: options.method ?? "GET",
      headers,
      body,
      signal: options.signal,
      credentials: "include",
    })
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") {
      throw error
    }
    throw new ApiError(
      0,
      "NETWORK_ERROR",
      "Cannot reach the API. Check that the FastAPI backend is running.",
    )
  }
}

async function parseError(response: Response): Promise<ApiError> {
  const payload = (await response.json().catch(() => null)) as ErrorPayload | null
  const error = payload?.error
  return new ApiError(
    response.status,
    error?.code ?? "UNKNOWN_ERROR",
    error?.message ?? `Request failed with status ${response.status}.`,
    error?.fields ?? [],
  )
}

/**
 * Typed fetch wrapper.
 *
 *   const page = await request<Page<Service>>("/api/v1/services")
 *
 * Throws `ApiError` for network failures and non-2xx responses so callers only
 * have to handle one kind of failure.
 */
export async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const auth = options.auth ?? true
  let response = await send(path, options)

  // A revoked or expired access cookie gets one refresh attempt and one retry.
  if (auth && response.status === 401) {
    const refreshed = await refreshSession()
    if (refreshed) {
      response = await send(path, options)
    }
  }

  if (response.status === 204) {
    return undefined as T
  }

  if (!response.ok) {
    const error = await parseError(response)
    if (auth && response.status === 401) {
      unauthorizedHandler?.(error.message)
    }
    throw error
  }

  return (await response.json()) as T
}
