// @vitest-environment jsdom
import { effectScope, nextTick, ref } from 'vue'
import { describe, expect, it, vi } from 'vitest'
import { emptyQuery } from '@/features/jobs/utils/jobQuery'
import type { JobQuery } from '@/features/jobs/types/jobQuery'
import { searchDebounceMs } from '@/shared/utils/useDebouncedSearch'
import { useJobFilters } from '@/features/jobs/utils/useJobFilters'

describe('job filter controls', () => {
  it('should apply a cleared search while retaining unapplied edits', async () => {
    const active = ref({ ...emptyQuery, q: 'Engineer', provider: 'source' })
    const applied = vi.fn((query: JobQuery) => { active.value = query })
    const scope = effectScope()
    try {
      const controls = scope.run(() => useJobFilters(() => active.value, applied))!
      expect(controls.initiallyExpanded).toBe(true)
      controls.draft.provider = 'new-source'
      controls.updateSearch('')
      await nextTick()
      expect(applied).toHaveBeenCalledWith({ ...emptyQuery, provider: 'source' })
      expect(controls.draft.provider).toBe('new-source')
      active.value = { ...emptyQuery }
      await nextTick()
      expect(controls.draft.provider).toBe('')
    } finally { scope.stop() }
  })

  it('should debounce typing using applied filters and cancel the pending search on submit', async () => {
    vi.useFakeTimers()
    const active = ref({ ...emptyQuery, provider: 'source' })
    const applied = vi.fn((query: JobQuery) => { active.value = query })
    const scope = effectScope()
    try {
      const controls = scope.run(() => useJobFilters(() => active.value, applied))!
      controls.draft.provider = 'new-source'
      controls.updateSearch('Pyth')
      vi.advanceTimersByTime(searchDebounceMs - 1)
      controls.updateSearch('Python')
      vi.advanceTimersByTime(searchDebounceMs - 1)
      expect(applied).not.toHaveBeenCalled()
      vi.advanceTimersByTime(1)
      await nextTick()
      expect(applied).toHaveBeenCalledExactlyOnceWith({ ...emptyQuery, q: 'Python', provider: 'source' })
      expect(controls.draft.provider).toBe('new-source')

      controls.draft.q = 'SQL'
      controls.updateSearch('SQL')
      controls.submitFilters()
      vi.runOnlyPendingTimers()
      expect(applied).toHaveBeenCalledTimes(2)
      expect(applied).toHaveBeenLastCalledWith({ ...emptyQuery, q: 'SQL', provider: 'new-source' })
    } finally {
      scope.stop()
      vi.useRealTimers()
    }
  })

  it('should expand invalid filters and detect partially entered salary criteria', () => {
    const scope = effectScope()
    try {
      const controls = scope.run(() => useJobFilters(() => emptyQuery, vi.fn()))!
      controls.filterPanel.value = document.createElement('details')
      expect(controls.hasSalaryFilter()).toBe(false)
      controls.draft.salary_period = 'year'
      expect(controls.hasSalaryFilter()).toBe(true)
      controls.revealInvalidFilter()
      expect(controls.filterPanel.value.open).toBe(true)
    } finally { scope.stop() }
  })
})
