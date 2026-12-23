import { afterEach, describe, expect, it, vi } from 'vitest'
import * as api from '@/api/client'
import type { Provider, Summary } from '@/api/types/responses'
import { useMarketData } from '@/features/market/utils/useMarketData'

describe('market data loading', () => {
  afterEach(() => vi.restoreAllMocks())

  it('should retain a successful response when another fails and clear the error on retry', async () => {
    const providers: Provider[] = []
    const summary: Summary = {
      eligibility_options: [], breakdowns: [], current_source_coverage: [],
      current_totals: { canonical_jobs: 0, unlinked_observations: 0 },
    }
    const get = vi.spyOn(api, 'get').mockResolvedValueOnce(providers)
      .mockRejectedValueOnce(new Error('Unavailable'))
      .mockResolvedValueOnce(providers).mockResolvedValueOnce(summary)
    const market = useMarketData()
    await market.loadMarket()
    expect(get).toHaveBeenNthCalledWith(1, '/providers')
    expect(get).toHaveBeenNthCalledWith(2, '/market/summary')
    expect(market.providers.value).toEqual(providers)
    expect(market.summary.value).toBeUndefined()
    expect(market.marketError.value).toBe('Unavailable')
    await market.loadMarket()
    expect(market.summary.value).toEqual(summary)
    expect(market.marketError.value).toBeUndefined()
  })
})
