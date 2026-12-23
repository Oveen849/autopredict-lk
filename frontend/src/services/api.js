// All communication with the Flask API lives in this one file.

const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:5000'

export class ApiError extends Error {
  constructor(message, details = [], status = 0) {
    super(message)
    this.name = 'ApiError'
    this.details = details // list of messages, for example one per invalid field
    this.status = status
  }
}

async function request(path, options = {}) {
  let response
  try {
    response = await fetch(`${API_URL}${path}`, {
      headers: { 'Content-Type': 'application/json' },
      ...options,
    })
  } catch {
    throw new ApiError('Cannot reach the server. Please check that it is running and try again.')
  }

  let data = null
  try {
    data = await response.json()
  } catch {
    // The server did not send JSON; handled below
  }

  if (!response.ok || (data && data.success === false)) {
    throw new ApiError(
      data?.error || 'Something went wrong. Please try again.',
      data?.details || [],
      response.status,
    )
  }
  return data
}

export const getHealth = () => request('/api/health')
export const getBrands = () => request('/api/vehicles/brands')
export const getModels = (brand) =>
  request(`/api/vehicles/models?brand=${encodeURIComponent(brand)}`)
export const getModelInfo = () => request('/api/model-info')
export const getAnalytics = () => request('/api/analytics')
export const predictPrice = (vehicle) =>
  request('/api/predict', { method: 'POST', body: JSON.stringify(vehicle) })