// @vitest-environment jsdom
import { createApp, h, nextTick } from 'vue'
import { describe, expect, it, vi } from 'vitest'
import type { MarketBucket } from '@/api/types/responses'
import MarketAdvancedStats from '@/features/market/MarketAdvancedStats.vue'
import MarketBreakdowns from '@/features/market/MarketBreakdowns.vue'

describe('market charts', () => {
  const snapshot = {
    oldest_observation: '2026-12-01T00:00:00Z',
    latest_observation: '2026-12-01T00:00:00Z',
  }
  const buckets: MarketBucket[] = [
    { ...snapshot, dimension: 'work_policy', value: 'remote', label: null, jobs: 8 },
    { ...snapshot, dimension: 'skill', value: 'python', label: 'Python', jobs: 4 },
    { ...snapshot, dimension: 'skill', value: 'sql', label: 'SQL', jobs: 1 },
    { ...snapshot, dimension: 'role', value: 'family:frontend-engineer', label: 'Frontend Engineer', jobs: 3 },
  ]

  it('should preserve job counts and drill-down links across chart and table views', async () => {
    const host = document.createElement('div')
    document.body.append(host)
    const app = createApp({ render: () => h(MarketBreakdowns, { buckets, sampleSize: 10 }) })
    app.mount(host)
    try {
      expect(host.querySelector<HTMLElement>('.bar')?.style.height).toBe('80%')
      expect(host.querySelector('.bar-link')?.getAttribute('aria-label')).toBe('remote: 8 jobs')
      expect(host.querySelector('.category')?.textContent).toBe('remote')
      const originalUrl = window.location.href
      host.querySelector<HTMLInputElement>('input[value="skill"]')!.click()
      await nextTick()
      host.querySelector<HTMLInputElement>('input[value="role"]')!.click()
      await nextTick()
      window.history.replaceState(null, '', originalUrl)
      const ranked = host.querySelector('#breakdown-skill')?.parentElement
      expect(ranked?.classList.contains('breakdown-wide')).toBe(true)
      expect(ranked?.querySelector<HTMLElement>('.ranked-bar')?.style.width).toBe('80%')
      expect(ranked?.querySelector('.ranked-count')?.textContent).toBe('4 jobs')
      expect(ranked?.querySelector('.ranked-link')?.getAttribute('href')).toBe('/?skill=Python')
      const role = host.querySelector('#breakdown-role')?.parentElement
      expect(role?.querySelector('h3')?.textContent).toBe('Top 10 role groups')
      expect(role?.querySelector('.ranked-link')?.getAttribute('href')).toBe('/?role_family=family%3Afrontend-engineer')
      const tableRadio = host.querySelector<HTMLInputElement>('input[value="table"]')!
      tableRadio.checked = true
      tableRadio.dispatchEvent(new Event('change'))
      await vi.waitFor(() => expect(host.querySelector('.bar')).toBeNull())
      expect(role?.querySelector('tbody a')?.getAttribute('href')).toBe('/?role_family=family%3Afrontend-engineer')
      expect(host.querySelector('tbody td')?.textContent).toBe('8')
      expect(host.querySelector('tbody a')?.getAttribute('href')).toBe('/?work_policy=remote')
    } finally {
      app.unmount()
      host.remove()
    }
  })

  it('should size bubbles by skill counts and give bubbles and rows the same drill-down', () => {
    const host = document.createElement('div')
    const app = createApp({ render: () => h(MarketAdvancedStats, { buckets, sampleSize: 10 }) })
    app.mount(host)
    try {
      const circles = Array.from(host.querySelectorAll('circle'))
      expect(circles).toHaveLength(2)
      const [python, sql] = circles.map((circle) => Number(circle.getAttribute('r')))
      expect((python / sql) ** 2).toBeCloseTo(4)
      expect(host.querySelector('svg a')?.getAttribute('href')).toBe('/?skill=Python')
      expect(host.querySelector('tbody a')?.getAttribute('href')).toBe('/?skill=Python')
      expect(host.querySelector('tbody td')?.textContent).toBe('4')
    } finally {
      app.unmount()
    }
  })
})
