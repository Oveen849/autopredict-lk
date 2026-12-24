// All communication with the Flask API lives in this one file.

const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:5000'

// How long to wait for an answer before giving up (milliseconds).
// VITE_API_TIMEOUT_MS exists only so you can test the timeout message.
const TEST_TIMEOUT_MS = Number(import.meta.env.VITE_API_TIMEOUT_MS) || 0
const DEFAULT_TIMEOUT_MS = TEST_TIMEOUT_MS || 20000
const PREDICT_TIMEOUT_MS = TEST_TIMEOUT_MS || 30000

// Safe requests (GET) that fail because of the network are tried again after these pauses.
const RETRY_DELAYS_MS = [800, 2000]
const RETRYABLE_STATUS = [502, 503, 504]

export class ApiError extends Error {
  constructor(message, details = [], status = 0, kind = 'server') {
    super(message)
    this.name = 'ApiError'
    this.details = details // list of messages, for example one per invalid field
    this.status = status
    this.kind = kind // 'network' | 'timeout' | 'server' | 'invalid'
  }
}

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms))

// One try. Gives up after timeoutMs.
async function attempt(path, options, timeoutMs) {
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), timeoutMs)

  let response
  let data = null
  try {
    response = await fetch(`${API_URL}${path}`, {
      headers: { 'Content-Type': 'application/json' },
      ...options,
      signal: controller.signal,
    })
    try {
      data = await response.json()
    } catch (parseError) {
      if (parseError.name === 'AbortError') throw parseError
      // The server did not send JSON; handled below
    }
  } catch (error) {
    if (error.name === 'AbortError') {
      throw new ApiError(
        'The server is taking too long to respond. Please try again in a moment.',
        [],
        0,
        'timeout',
      )
    }
    throw new ApiError(
      'Cannot reach the server. Please check that it is running and try again.',
      [],
      0,
      'network',
    )
  } finally {
    clearTimeout(timer)
  }

  if (!response.ok || (data && data.success === false)) {
    throw new ApiError(
      data?.error || 'Something went wrong. Please try again.',
      data?.details || [],
      response.status,
      response.status >= 500 ? 'server' : 'invalid',
    )
  }
  return data
}

// Reads (GET) are retried on network problems. Writes (POST) are never retried automatically,
// because a retry could save the same prediction twice.
async function request(path, options = {}, timeoutMs = DEFAULT_TIMEOUT_MS) {
  const delays = (options.method || 'GET') === 'GET' ? RETRY_DELAYS_MS : []

  for (let tryNumber = 0; ; tryNumber += 1) {
    try {
      return await attempt(path, options, timeoutMs)
    } catch (error) {
      const canRetry =
        error.kind === 'network' ||
        error.kind === 'timeout' ||
        RETRYABLE_STATUS.includes(error.status)
      if (!canRetry || tryNumber >= delays.length) throw error
      await sleep(delays[tryNumber])
    }
  }
}

export const getHealth = () => request('/api/health')
export const getBrands = () => request('/api/vehicles/brands')
export const getModels = (brand) =>
  request(`/api/vehicles/models?brand=${encodeURIComponent(brand)}`)
export const getModelInfo = () => request('/api/model-info')
export const getAnalytics = () => request('/api/analytics')
export const predictPrice = (vehicle) =>
  request('/api/predict', { method: 'POST', body: JSON.stringify(vehicle) }, PREDICT_TIMEOUT_MS)