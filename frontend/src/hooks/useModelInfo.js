import { useEffect, useState } from 'react'
import { getModelInfo } from '../services/api'

// Returns the model information from the API, or null while loading / if the API is offline
export default function useModelInfo() {
  const [info, setInfo] = useState(null)

  useEffect(() => {
    let cancelled = false
    getModelInfo()
      .then((data) => {
        if (!cancelled) setInfo(data)
      })
      .catch(() => {
        if (!cancelled) setInfo(null)
      })
    return () => {
      cancelled = true
    }
  }, [])

  return info
}