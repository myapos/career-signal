// @vitest-environment jsdom
import { createApp, h, nextTick } from 'vue'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { SkillRelationships } from '@/api/types/responses'
import MarketSkillRelationships from '@/features/market/MarketSkillRelationships.vue'
import MarketSkillRadar from '@/features/market/MarketSkillRadar.vue'

describe('advanced skill charts', () => {
  beforeEach(() => vi.useFakeTimers())
  afterEach(() => vi.useRealTimers())

  const data: SkillRelationships = {
    sample: 10,
    matched_jobs: 5,
    skill_catalog: ['AWS', 'Python', 'Terraform'],
    covered_jobs: 7,
    skills: [{ label: 'Python', jobs: 5 }, { label: 'AWS', jobs: 3 }],
    pairs: [{ first: 'AWS', second: 'Python', jobs: 3 }],
    roles: [
      { value: 'python engineer', label: 'Python Engineer', jobs: 6, covered_jobs: 5, skills: { Python: 5, AWS: 3 } },
      { value: 'aws engineer', label: 'AWS Engineer', jobs: 3, covered_jobs: 2, skills: { AWS: 2 } },
    ],
  }

  it('should render pair, category and role evidence with matching drill-down filters', () => {
    const host = document.createElement('div')
    const app = createApp({ render: () => h(MarketSkillRelationships, { data }) })
    app.mount(host)
    try {
      expect(host.querySelector('svg[aria-label="Skill co-occurrence graph"] line')).toBeTruthy()
      expect(host.querySelector('[aria-label="Skill pair counts"] a')?.getAttribute('href'))
        .toBe('/?skill=AWS&skill_with=Python')
      expect(host.querySelectorAll('svg .tile')).toHaveLength(2)
      expect(host.querySelector('[aria-label="Skill counts by category"]')?.textContent)
        .toContain('Infrastructure')
      const cell = host.querySelector<HTMLAnchorElement>('.heatmap a[aria-label^="Python Engineer, 3 of 5 with descriptions mention AWS"]')
      expect(cell?.getAttribute('href')).toBe('/?role_family=python+engineer&skill=AWS')
      expect(cell?.textContent?.trim()).toBe('60%')
      expect(cell?.getAttribute('aria-label')).toContain('3 of 5 with descriptions mention AWS')
    } finally {
      app.unmount()
    }
  })

  it('should expose coverage counts and keep percentages as direct Jobs links', () => {
    const host = document.createElement('div')
    const app = createApp({ render: () => h(MarketSkillRelationships, { data }) })
    app.mount(host)
    try {
      const cell = host.querySelector<HTMLAnchorElement>('.heatmap a[aria-label^="Python Engineer, 3 of 5 with descriptions mention AWS"]')!
      expect(cell.closest('td')?.title).toBe(
        '3 of 5 with descriptions mention AWS. 2 without a match. 1 excluded for missing descriptions.',
      )
      expect(cell.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }))).toBe(true)
      expect(host.querySelector('dialog')).toBeNull()
    } finally {
      app.unmount()
    }
  })

  it('should drag the heatmap sideways and suppress the drag click only', () => {
    const host = document.createElement('div')
    const app = createApp({ render: () => h(MarketSkillRelationships, { data }) })
    app.mount(host)
    try {
      const region = host.querySelector<HTMLElement>('.heatmap')!
      const link = region.querySelector('th[scope=row] a')!
      Object.defineProperties(region, {
        scrollWidth: { value: 800 },
        clientWidth: { value: 400 },
        setPointerCapture: { value: () => undefined },
      })
      const pointer = (target: EventTarget, type: string, clientX: number) => {
        target.dispatchEvent(Object.assign(
          new MouseEvent(type, { bubbles: true, clientX, cancelable: true }),
          { pointerId: 1, pointerType: 'mouse' },
        ))
      }
      const click = (detail: number) => link.dispatchEvent(
        new MouseEvent('click', { bubbles: true, cancelable: true, detail }),
      )

      pointer(link, 'pointerdown', 200)
      pointer(region, 'pointermove', 150)
      pointer(region, 'pointerup', 150)
      expect(region.scrollLeft).toBe(50)
      expect(click(0)).toBe(true)
      expect(click(1)).toBe(false)

      pointer(link, 'pointerdown', 200)
      pointer(link, 'pointerup', 200)
      expect(click(1)).toBe(true)
    } finally {
      app.unmount()
    }
  })

  it('should let candidates select every role skill beyond the eight radar axes', async () => {
    const host = document.createElement('div')
    const skills = Object.fromEntries(Array.from({ length: 10 }, (_, index) => [`Skill ${index}`, 1]))
    const roles = [{ ...data.roles[0], skills }]
    const app = createApp({ render: () => h(MarketSkillRadar, { roles, skill_catalog: ['SQLAlchemy', ...Object.keys(skills)] }) })
    app.mount(host)
    try {
      const search = host.querySelector<HTMLInputElement>('input[type="search"]')!
      search.value = 'alchemy'
      search.dispatchEvent(new Event('input'))
      vi.runOnlyPendingTimers()
      await nextTick()
      expect(host.querySelectorAll('input[type="checkbox"]')).toHaveLength(1)
      expect(host.querySelector('input[value="SQLAlchemy"]')).toBeTruthy()

      search.value = 'skill'
      search.dispatchEvent(new Event('input'))
      vi.runOnlyPendingTimers()
      await nextTick()
      const inputs = host.querySelectorAll<HTMLInputElement>('input[type="checkbox"]')
      expect(inputs).toHaveLength(10)
      for (const input of Array.from(inputs)) {
        input.checked = true
        input.dispatchEvent(new Event('change'))
        await nextTick()
      }
      await nextTick()
      expect(host.querySelectorAll('input:checked')).toHaveLength(10)
      expect(host.querySelectorAll('svg[aria-label="Role demand and temporary candidate skills"] rect')).toHaveLength(8)
      expect(host.querySelectorAll('tbody tr')).toHaveLength(10)
      expect(host.querySelector('[aria-live="polite"]')?.textContent).toContain('10 of 10')
    } finally {
      app.unmount()
    }
  })

  it('should find roles across the heatmap and focus existing rows without duplicating them', async () => {
    const host = document.createElement('div')
    const extraRoles = Array.from({ length: 10 }, (_, index) => ({
      ...data.roles[0], value: `role-${index}`, label: `Role ${index}`,
    }))
    const allRoles = { ...data, roles: [...extraRoles, ...data.roles] }
    const app = createApp({
      render: () => h(MarketSkillRelationships, { data: allRoles }),
    })
    document.body.append(host)
    app.mount(host)
    try {
      expect(host.querySelectorAll('.heatmap tbody tr')).toHaveLength(10)
      const heatmapSearch = host.querySelector<HTMLInputElement>('.heatmap-role-controls [role="combobox"]')!
      heatmapSearch.value = 'Role 4'
      heatmapSearch.dispatchEvent(new Event('input'))
      vi.runOnlyPendingTimers()
      await nextTick()
      expect(host.querySelector('.heatmap-role-controls [role="option"]')?.textContent?.trim()).toBe('Role 4')
      heatmapSearch.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter' }))
      await nextTick()
      expect(document.activeElement).toBe(host.querySelectorAll('.heatmap tbody tr')[4])
      expect(host.querySelectorAll('.heatmap tbody tr')).toHaveLength(10)
      heatmapSearch.value = 'AWS Engineer'
      heatmapSearch.dispatchEvent(new Event('input'))
      await nextTick()
      expect(host.querySelectorAll('.heatmap tbody tr')).toHaveLength(10)
      heatmapSearch.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter' }))
      await nextTick()
      expect(host.querySelectorAll('.heatmap tbody tr')).toHaveLength(11)
      expect(host.querySelector('.heatmap tbody tr:first-child a')?.getAttribute('href')).toBe('/?role_family=aws+engineer')
      expect(document.activeElement).toBe(host.querySelector('.heatmap tbody tr.selected-role'))
      expect(document.activeElement?.textContent).toContain('AWS Engineer')
      heatmapSearch.value = 'Python'
      heatmapSearch.dispatchEvent(new Event('input'))
      vi.runOnlyPendingTimers()
      await nextTick()
      host.querySelector<HTMLButtonElement>('[aria-label="Clear heatmap role search"]')!.click()
      await nextTick()
      expect(host.querySelectorAll('.heatmap tbody tr')).toHaveLength(11)
      expect(host.querySelectorAll('.heatmap-role-controls [role="option"]')).toHaveLength(12)
      host.querySelector<HTMLButtonElement>('[aria-label="Remove AWS Engineer from heatmap"]')!.click()
      heatmapSearch.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }))
      await nextTick()
      expect(host.querySelectorAll('.heatmap tbody tr')).toHaveLength(10)
      host.querySelector<HTMLButtonElement>('[aria-label="Remove Role 4 from heatmap"]')!.click()
      await nextTick()
      expect(host.querySelectorAll('.heatmap tbody tr')).toHaveLength(9)
      heatmapSearch.value = 'Role 4'
      heatmapSearch.dispatchEvent(new Event('input'))
      heatmapSearch.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter' }))
      await nextTick()
      expect(host.querySelectorAll('.heatmap tbody tr')).toHaveLength(10)
      expect(host.querySelector('[aria-label="Remove Role 4 from heatmap"]')).toBeTruthy()
      const field = host.querySelector<HTMLInputElement>('input[value="Python"]')!
      field.checked = true
      field.dispatchEvent(new Event('change'))
      const roleSearch = host.querySelectorAll<HTMLInputElement>('[role="combobox"]')[1]
      expect(roleSearch.value).toBe('Role 0')
      roleSearch.value = ' AWS '
      roleSearch.dispatchEvent(new Event('input'))
      vi.runOnlyPendingTimers()
      await nextTick()
      expect(Array.from(host.querySelectorAll('[role="option"]'), (option) => option.textContent?.trim()))
        .toEqual(['AWS Engineer'])
      roleSearch.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter' }))
      await nextTick()
      expect(roleSearch.value).toBe('AWS Engineer')
      expect(roleSearch.getAttribute('aria-expanded')).toBe('false')
      host.querySelector<HTMLButtonElement>('[aria-label="Clear role search"]')!.click()
      await nextTick()
      expect(roleSearch.value).toBe('')
      expect(host.querySelectorAll('[role="option"]')).toHaveLength(12)
      roleSearch.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }))
      await nextTick()
      expect(roleSearch.value).toBe('AWS Engineer')
      expect(host.querySelector('[role="listbox"]')).toBeNull()
      const rows = host.querySelectorAll('[aria-label="Candidate skill comparison"] tbody tr')
      expect(rows[0].textContent).toContain('AWS2 of 2 (100%)Unselected')
      expect(rows).toHaveLength(1)
      expect(host.querySelector<HTMLInputElement>('input[value="Python"]')?.checked).toBe(true)
      expect(host.querySelector('[aria-live="polite"]')?.textContent).toContain('0 of 1')
    } finally {
      app.unmount()
      host.remove()
    }
  })
})
