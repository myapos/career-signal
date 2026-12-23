// @vitest-environment jsdom
import { afterEach, describe, expect, it } from 'vitest'
import { companyKey, companyWatchlist } from '@/features/watchlist/utils/companyWatchlist'

describe('company watchlist storage', () => {
  const storageKey = 'careersignal.company-watchlist'

  afterEach(() => {
    localStorage.clear()
    window.dispatchEvent(new Event('pageshow'))
  })

  it('should load valid unique names from browser storage', () => {
    localStorage.setItem(storageKey, JSON.stringify(['  Fixture  ', 'fixture', '', 42, 'Another']))
    window.dispatchEvent(new StorageEvent('storage', { key: storageKey }))
    expect(companyWatchlist.companies.value).toEqual(['Fixture', 'Another'])
    expect(companyWatchlist.isSaved(' FIXTURE ')).toBe(true)
  })

  it('should normalize names for matching and reject blank changes', () => {
    expect(companyKey(' Fixture Labs ')).toBe('fixture labs')
    expect(companyWatchlist.setSaved('  ', true)).toBe(false)
    expect(localStorage.getItem(storageKey)).toBeNull()
  })

  it('should report corrupt storage and recover when storage becomes valid', () => {
    localStorage.setItem(storageKey, '{')
    window.dispatchEvent(new Event('pageshow'))
    expect(companyWatchlist.storageError.value).toMatch(/could not be loaded/)
    localStorage.setItem(storageKey, JSON.stringify(['Fixture']))
    window.dispatchEvent(new Event('pageshow'))
    expect(companyWatchlist.companies.value).toEqual(['Fixture'])
    expect(companyWatchlist.storageError.value).toBe('')
  })
})
