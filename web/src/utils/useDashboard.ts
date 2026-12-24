import { onMounted, ref } from 'vue'
import { useMarketData } from '@/features/market/utils/useMarketData'

export function useDashboard(pathname: string) {
  const { summary, providers, marketError, loadMarket } = useMarketData()
  const refreshRevision = ref(0)

  function refreshDashboard() {
    refreshRevision.value++
    void loadMarket()
  }
  const path = pathname.replace(/\/$/, '')
  const isMarket = path === '/market'
  const isWatchlist = path === '/watchlist'
  const isCandidate = path === '/candidate'
  const isAccount = path === '/account'
  const title = `CareerSignal · ${isAccount ? 'My Account' : isCandidate ? 'Candidate' : isWatchlist ? 'Watchlist' : isMarket ? 'Market' : 'Jobs'}`

  onMounted(() => {
    if (!isWatchlist && !isCandidate && !isAccount) void loadMarket()
  })

  return { summary, providers, marketError, loadMarket, refreshRevision, refreshDashboard, isMarket, isWatchlist, isCandidate, isAccount, title }
}
