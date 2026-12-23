// @vitest-environment jsdom
import { effectScope, nextTick } from 'vue'
import { afterEach, describe, expect, it } from 'vitest'
import { useBreakdownSelection } from '@/features/market/utils/useBreakdownSelection'

describe('market breakdown selection', () => {
  afterEach(() => history.replaceState(null, '', '/'))

  it('should read the URL and replace it when the selection changes', async () => {
    history.replaceState({ marker: true }, '', '/market?breakdown=role&other=keep')
    const scope = effectScope()
    try {
      const selected = scope.run(useBreakdownSelection)!
      expect(selected.value).toEqual(['role'])
      selected.value = ['salary', 'company']
      await nextTick()
      const params = new URLSearchParams(location.search)
      expect(params.getAll('breakdown')).toEqual(['salary', 'company'])
      expect(params.get('other')).toBe('keep')
      expect(history.state).toEqual({ marker: true })
    } finally { scope.stop() }
  })
})
