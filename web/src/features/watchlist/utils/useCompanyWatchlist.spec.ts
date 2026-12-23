// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from 'vitest'
import { companyWatchlist } from '@/features/watchlist/utils/companyWatchlist'
import { jobsLink, useCompanyWatchlist } from '@/features/watchlist/utils/useCompanyWatchlist'

describe('company watchlist actions', () => {
  afterEach(() => {
    vi.restoreAllMocks()
    localStorage.clear()
    window.dispatchEvent(new Event('pageshow'))
    document.body.replaceChildren()
  })

  it('should sort companies and encode the exact company value in the jobs link', () => {
    companyWatchlist.setSaved('Zebra', true)
    companyWatchlist.setSaved('A &amp; B', true)
    expect(useCompanyWatchlist().sorted.value).toEqual(['A &amp; B', 'Zebra'])
    const url = new URL(jobsLink('A &amp; B'), window.location.origin)
    expect(url.searchParams.get('company')).toBe('A &amp; B')
  })

  it('should announce removal and send focus to the heading when no companies remain', async () => {
    companyWatchlist.setSaved('Fixture', true)
    const watchlist = useCompanyWatchlist()
    const heading = document.createElement('h2')
    heading.tabIndex = -1
    document.body.append(heading)
    watchlist.heading.value = heading
    await watchlist.remove('Fixture', 0)
    expect(watchlist.sorted.value).toEqual([])
    expect(watchlist.announcement.value).toBe('Fixture removed from your watchlist.')
    expect(document.activeElement).toBe(heading)
  })

  it('should preserve the list when storage rejects a removal', async () => {
    companyWatchlist.setSaved('Fixture', true)
    vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => { throw new Error('Unavailable') })
    const watchlist = useCompanyWatchlist()
    await watchlist.remove('Fixture', 0)
    expect(watchlist.sorted.value).toEqual(['Fixture'])
    expect(watchlist.storageError.value).toMatch(/could not be saved/)
    expect(watchlist.announcement.value).toBe('')
  })
})
