import { useEffect, useState } from 'react'
import { getAnalytics } from '../services/api'

// Returns { data, error, loading } for the dashboard
export default function useAnalytics() {
  const [state, setState] = useState({ data: null, error: null, loading: true })

  useEffect(() => {
    let cancelled = false
    getAnalytics()
      .then((data) => {
        if (!cancelled) setState({ data, error: null, loading: false })
      })
      .catch((error) => {
        if (!cancelled) setState({ data: null, error, loading: false })
      })
    return () => {
      cancelled = true
    }
  }, [])

  return state
}