// @vitest-environment jsdom
import { createApp, h, nextTick, shallowRef } from 'vue'
import { describe, expect, it } from 'vitest'
import MarketRoleSelect from '@/features/market/MarketRoleSelect.vue'
import { useMarketRoleSelect } from '@/features/market/utils/useMarketRoleSelect'

describe('market role picker state', () => {
  it('should navigate without selecting until confirmed and reset a cancelled search', async () => {
    const roles = ['Data', 'Platform'].map((label) => ({
      value: label.toLowerCase(), label, jobs: 1, covered_jobs: 1, skills: { Python: 1 },
    }))
    const field = document.createElement('input')
    const selections: string[] = []
    const picker = useMarketRoleSelect(() => roles, (role) => selections.push(role), shallowRef(field), 'roles')
    await picker.moveActive(new KeyboardEvent('keydown'), -1)
    expect(picker.active.value).toBe(1)
    picker.acceptActive(new KeyboardEvent('keydown', { isComposing: true }))
    expect(selections).toEqual([])
    picker.acceptActive(new KeyboardEvent('keydown'))
    expect(selections).toEqual(['platform'])
    expect(picker.open.value).toBe(false)
    picker.clearSearch()
    expect(picker.query.value).toBe('')
    expect(picker.matches.value).toEqual(roles)
    picker.closeList()
    expect(picker.query.value).toBeNull()
  })

  it('should keep the clear button usable when keyboard focus leaves the search field', async () => {
    const host = document.createElement('div')
    const outside = document.createElement('button')
    document.body.append(host, outside)
    const app = createApp({ render: () => h(MarketRoleSelect, { roles: [] }) })
    app.mount(host)
    try {
      const field = host.querySelector('input')!
      field.focus()
      field.value = 'frontend'
      field.dispatchEvent(new Event('input', { bubbles: true }))
      await nextTick()

      const clear = host.querySelector<HTMLButtonElement>('[aria-label="Clear role search"]')!
      clear.focus()
      await nextTick()
      expect(document.activeElement).toBe(clear)
      expect(host.contains(clear)).toBe(true)
      expect(field.value).toBe('frontend')

      clear.click()
      await nextTick()
      expect(document.activeElement).toBe(field)
      expect(field.value).toBe('')
      expect(field.getAttribute('aria-expanded')).toBe('true')

      outside.focus()
      await nextTick()
      expect(field.getAttribute('aria-expanded')).toBe('false')
    } finally {
      app.unmount()
      host.remove()
      outside.remove()
    }
  })

})
