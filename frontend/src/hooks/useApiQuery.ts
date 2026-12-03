import { useCallback, useEffect, useRef, useState } from "react"

import { getErrorMessage } from "../lib/format"

interface QueryState<T> {
  data: T | null
  loading: boolean
  error: string | null
}

/**
 * Load data with a small loading/error/reload state machine.
 *
 * `loader` is kept in a ref so callers can pass an inline function without
 * re-fetching on every render; `deps` says when a fetch is actually needed.
 */
export function useApiQuery<T>(loader: () => Promise<T>, deps: unknown[]) {
  const [state, setState] = useState<QueryState<T>>({
    data: null,
    loading: true,
    error: null,
  })
  const [version, setVersion] = useState(0)
  const loaderRef = useRef(loader)

  useEffect(() => {
    loaderRef.current = loader
  }, [loader])

  useEffect(() => {
    let active = true
    // eslint-disable-next-line react-hooks/set-state-in-effect -- loading state is part of the fetch lifecycle
    setState((previous) => ({ data: previous.data, loading: true, error: null }))

    loaderRef
      .current()
      .then((data) => {
        if (active) setState({ data, loading: false, error: null })
      })
      .catch((error: unknown) => {
        if (active) setState({ data: null, loading: false, error: getErrorMessage(error) })
      })

    return () => {
      active = false
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps -- deps are supplied by the caller
  }, [...deps, version])

  const reload = useCallback(() => setVersion((current) => current + 1), [])

  return { ...state, reload }
}
