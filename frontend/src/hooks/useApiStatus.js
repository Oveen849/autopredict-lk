import { useEffect, useState } from 'react'
import { getHealth } from '../services/api'

// Returns 'checking', 'online', 'degraded' (API up, model missing) or 'offline'
export default function useApiStatus() {
  const [status, setStatus] = useState('checking')

  useEffect(() => {
    let cancelled = false
    getHealth()
      .then((data) => {
        if (!cancelled) setStatus(data.model_loaded ? 'online' : 'degraded')
      })
      .catch(() => {
        if (!cancelled) setStatus('offline')
      })
    return () => {
      cancelled = true
    }
  }, [])

  return status
}