export function safeLink(value: string) {
  try {
    const parsed = new URL(value)
    return ['https:', 'http:'].includes(parsed.protocol) ? parsed.href : undefined
  } catch {
    return undefined
  }
}

export function date(value: string | null) {
  return value ? new Date(value).toLocaleString() : '—'
}

export function listingText(value: string) {
  return value.replace(/&(?:#[0-9]+|#x[0-9a-f]+|[a-z][a-z0-9]*);/gi, (entity) => {
    const decoder = document.createElement('textarea')
    // Only the matched entity reaches the decoder. Vue renders its value as text.
    decoder.innerHTML = entity
    return decoder.value
  })
}

export function providerName(id: string, providers?: readonly { provider: string; attribution: string }[]) {
  return providers?.find((provider) => provider.provider === id)?.attribution ?? id
}
