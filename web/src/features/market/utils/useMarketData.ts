import { ref } from 'vue'
import { get } from '@/api/client'
import type { Provider, Summary } from '@/api/types/responses'

export function useMarketData() {
  const summary = ref<Summary>()
  const providers = ref<Provider[]>()
  const marketError = ref<string>()
  async function loadMarket() {
    marketError.value = undefined
    const [health, counts] = await Promise.allSettled([
      get<Provider[]>('/providers'),
      get<Summary>('/market/summary'),
    ])
    if (health.status === 'fulfilled') providers.value = health.value
    if (counts.status === 'fulfilled') summary.value = counts.value
    const failure = [health, counts].find((result) => result.status === 'rejected')
    if (failure) {
      marketError.value = failure.reason instanceof Error
        ? failure.reason.message
        : 'Request failed'
    }
  }

  return { summary, providers, marketError, loadMarket }
}
