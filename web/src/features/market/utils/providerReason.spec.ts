import { describe, expect, it } from 'vitest'
import { reasonLabel } from '@/features/market/utils/providerReason'

describe('provider reason', () => {
  it('should format known statuses and humanize other reason codes', () => {
    expect(reasonLabel('http_503')).toBe('HTTP 503')
    expect(reasonLabel('page_limit_reached')).toBe('Page limit reached')
    expect(reasonLabel('request_or_response_failed')).toBe('Provider request or response failed')
    expect(reasonLabel('rate_limited')).toBe('rate limited')
  })
})
