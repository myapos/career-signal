// @vitest-environment jsdom
import { describe, expect, it } from 'vitest'
import { date, listingText, providerName, safeLink } from '@/shared/utils/display'

describe('shared display helpers', () => {
  it('should allow absolute HTTP and HTTPS links and reject unsafe or incomplete URLs', () => {
    expect(safeLink('http://example.test')).toBe('http://example.test/')
    expect(safeLink('https://example.test/jobs')).toBe('https://example.test/jobs')
    expect(safeLink('javascript:void(0)')).toBeUndefined()
    expect(safeLink('/jobs')).toBeUndefined()
  })

  it('should decode entities as text and preserve literal angle brackets', () => {
    expect(listingText('A &#038; B &lt;Lead&gt; <Senior>')).toBe('A & B <Lead> <Senior>')
  })

  it('should show a localized timestamp or a placeholder when missing', () => {
    const timestamp = '2026-01-02T03:04:05Z'
    expect(date(timestamp)).toBe(new Date(timestamp).toLocaleString())
    expect(date(null)).toBe('—')
  })

  it('should show provider attribution and fall back to the provider ID', () => {
    const providers = [{ provider: 'fictional', attribution: 'Fictional Jobs' }]
    expect(providerName('fictional', providers)).toBe('Fictional Jobs')
    expect(providerName('unknown', providers)).toBe('unknown')
    expect(providerName('fictional')).toBe('fictional')
  })
})
