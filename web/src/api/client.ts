export class ApiError extends Error {
  constructor(public readonly status: number, message = 'Request failed') {
    super(message)
  }
}

export function get<T>(path: string): Promise<T> {
  return request<T>(path)
}

export function postJson<T>(path: string, data: unknown, headers: Record<string, string> = {}): Promise<T> {
  return request<T>(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...headers },
    body: JSON.stringify(data),
  })
}

export function postWithCsrf(path: string, csrfToken: string): Promise<void> {
  return request<void>(path, {
    method: 'POST',
    headers: { 'X-CSRF-Token': csrfToken },
  })
}

export function putJsonWithCsrf<T>(
  path: string,
  data: unknown,
  csrfToken: string,
): Promise<T> {
  return request<T>(path, {
    method: 'PUT',
    headers: {
      'Content-Type': 'application/json',
      'X-CSRF-Token': csrfToken,
    },
    body: JSON.stringify(data),
  })
}

export function deleteWithCsrf(path: string, csrfToken: string): Promise<void> {
  return request<void>(path, {
    method: 'DELETE',
    headers: { 'X-CSRF-Token': csrfToken },
  })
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
  if (response.status === 204) return undefined as T
  return response.json() as Promise<T>
}

export type CvDocumentFormat = 'pdf' | 'docx' | 'odt'

const cvMediaTypes: Record<CvDocumentFormat, string> = {
  pdf: 'application/pdf',
  docx: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
  odt: 'application/vnd.oasis.opendocument.text',
}

export function previewDocument<T>(file: File, kind: CvDocumentFormat, token: string, signal: AbortSignal) {
  return request<T>('/candidate/cv/' + kind, {
    method: 'POST',
    headers: {
      'X-CSRF-Token': token,
      'Content-Type': cvMediaTypes[kind],
    },
    body: file,
    signal,
    cache: 'no-store',
  })
}
