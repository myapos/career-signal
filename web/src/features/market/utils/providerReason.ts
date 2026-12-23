export function reasonLabel(reason: string) {
  if (reason === 'page_limit_reached') return 'Page limit reached'
  if (reason === 'request_or_response_failed') return 'Provider request or response failed'
  if (/^http_\d{3}$/.test(reason)) return 'HTTP ' + reason.slice(5)
  return reason.replaceAll('_', ' ')
}
