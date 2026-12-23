import { ref, watch } from 'vue'
import { readBreakdownSelection, withBreakdownSelection } from '@/features/market/utils/marketBreakdownQuery'

export function useBreakdownSelection() {
  const selected = ref(readBreakdownSelection(window.location.search))
  watch(selected, (fields) => {
    const url = withBreakdownSelection(window.location.href, fields)
    window.history.replaceState(window.history.state, '', url)
  })
  return selected
}
