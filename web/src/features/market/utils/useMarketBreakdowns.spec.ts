// @vitest-environment jsdom
import { effectScope, nextTick } from 'vue'
import { describe, expect, it } from 'vitest'
import { useMarketBreakdowns } from '@/features/market/utils/useMarketBreakdowns'

describe('market breakdown state', () => {
  it('should restore selected sections from the URL and preserve them when changing view', async () => {
    const original = window.location.href
    window.history.replaceState(null, '', '/market?breakdown=role')
    const scope = effectScope()
    const view = scope.run(() => useMarketBreakdowns(() => []))!
    try {
      expect(view.sections.value.map(({ field }) => field)).toEqual(['role'])
      view.display.value = 'table'
      view.selected.value = ['role', 'skill']
      await nextTick()
      expect(view.display.value).toBe('table')
      expect(view.sections.value.map(({ field }) => field)).toEqual(['role', 'skill'])
      expect(new URLSearchParams(window.location.search).getAll('breakdown')).toEqual(['role', 'skill'])
    } finally {
      scope.stop()
      window.history.replaceState(null, '', original)
    }
  })
})
