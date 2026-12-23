import { computed, ref } from 'vue'
import type { MarketBucket } from '@/api/types/responses'
import { useBreakdownSelection } from '@/features/market/utils/useBreakdownSelection'
import { buildBreakdownSections } from '@/features/market/utils/marketBreakdownSections'

export function useMarketBreakdowns(buckets: () => MarketBucket[]) {
  const selected = useBreakdownSelection()
  const display = ref<'chart' | 'table'>('chart')
  const sections = computed(() => buildBreakdownSections(buckets(), selected.value))

  return { selected, display, sections }
}
