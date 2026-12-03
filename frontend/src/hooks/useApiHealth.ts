import { useEffect, useState } from "react"

import { API_URL } from "../api/client"

export type ApiHealth = "checking" | "online" | "offline"

/**
 * Pings GET /health once on mount so the footer can show whether the backend
 * at VITE_API_URL is reachable. This is a development convenience, not a
 * replacement for real request error handling.
 */
export function useApiHealth(): ApiHealth {
  const [status, setStatus] = useState<ApiHealth>("checking")

  useEffect(() => {
    const controller = new AbortController()

    fetch(`${API_URL}/health`, { signal: controller.signal })
      .then((response) => setStatus(response.ok ? "online" : "offline"))
      .catch((error: unknown) => {
        if (error instanceof DOMException && error.name === "AbortError") {
          return
        }
        setStatus("offline")
      })

    return () => controller.abort()
  }, [])

  return status
}
