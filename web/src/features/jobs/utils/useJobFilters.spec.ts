// @vitest-environment jsdom
import { effectScope, nextTick, ref } from 'vue'
import { describe, expect, it, vi } from 'vitest'
import { emptyQuery } from '@/features/jobs/utils/jobQuery'
import type { JobQuery } from '@/features/jobs/types/jobQuery'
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
      const input = document.createElement('input')
      input.addEventListener('input', controls.resetSearchOnClear)
      input.dispatchEvent(new Event('input'))
      await nextTick()
      expect(applied).toHaveBeenCalledWith({ ...emptyQuery, provider: 'source' })
      expect(controls.draft.provider).toBe('new-source')
      active.value = { ...emptyQuery }
      await nextTick()
      expect(controls.draft.provider).toBe('')
    } finally { scope.stop() }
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
