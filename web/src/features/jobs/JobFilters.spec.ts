// @vitest-environment jsdom
import { createApp, h, nextTick } from 'vue'
import { describe, expect, it, vi } from 'vitest'
import JobFilters from '@/features/jobs/JobFilters.vue'
import { emptyQuery } from '@/features/jobs/utils/jobQuery'

describe('clearable job filters', () => {
  it('should keep the active role group field editable after clearing its draft', async () => {
    const activeQuery = { ...emptyQuery, role_family: 'family:data-engineer' }
    const host = document.createElement('div')
    const app = createApp({
      render: () => h(JobFilters, { activeQuery, jobsLoading: false }),
    })
    app.mount(host)

    try {
      const field = Array.from(host.querySelectorAll('input'))
        .find((input) => input.value === activeQuery.role_family)!
      field.value = ''
      field.dispatchEvent(new Event('input'))
      await nextTick()
      expect(host.contains(field)).toBe(true)
    } finally {
      app.unmount()
    }
  })

  it('should clear both fields and immediately apply only the cleared search', async () => {
    const activeQuery = { ...emptyQuery, q: 'Engineer', salary_minimum: '50000' }
    const apply = vi.fn()
    const host = document.createElement('div')
    document.body.append(host)
    const app = createApp({
      render: () => h(JobFilters, { activeQuery, jobsLoading: false, onApply: apply }),
    })
    app.mount(host)

    try {
      host.querySelector<HTMLButtonElement>('[aria-label="Clear minimum pay"]')!.click()
      await nextTick()
      const minimum = host.querySelector<HTMLInputElement>('#job-minimum-pay')!
      expect(minimum.value).toBe('')
      expect(document.activeElement).toBe(minimum)
      expect(host.querySelector('[aria-label="Clear minimum pay"]')).toBeNull()
      expect(apply).not.toHaveBeenCalled()

      host.querySelector<HTMLButtonElement>('[aria-label="Clear title or company"]')!.click()
      await nextTick()
      const search = host.querySelector<HTMLInputElement>('#job-search')!
      expect(search.value).toBe('')
      expect(document.activeElement).toBe(search)
      expect(host.querySelector('[aria-label="Clear title or company"]')).toBeNull()
      expect(apply).toHaveBeenCalledExactlyOnceWith({ ...activeQuery, q: '' })
    } finally {
      app.unmount()
      host.remove()
    }
  })
})
