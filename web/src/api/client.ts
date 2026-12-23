export class ApiError extends Error {
  constructor(public readonly status: number, message = 'Request failed') {
    super(message)
  }
}

export function get<T>(path: string): Promise<T> {
  return request<T>(path)
}

export function startRefresh<T>(key: string, firstRun = false): Promise<T> {
  return request<T>(firstRun ? '/refresh?first_run=true' : '/refresh', {
    method: 'POST',
    headers: { 'Idempotency-Key': key },
  })
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch('/api/v1' + path, init)
  if (!response.ok) {
    if ([409, 422, 503].includes(response.status)) {
      const body = await response.json().catch(() => undefined)
      if (typeof body?.detail === 'string') throw new ApiError(response.status, body.detail)
    }
    throw new ApiError(response.status)
  }
  return response.json() as Promise<T>
}
