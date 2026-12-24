// @vitest-environment jsdom
import { createApp, h, nextTick, ref } from 'vue'
import { describe, expect, it } from 'vitest'
import PaginatedList from '@/shared/PaginatedList.vue'

describe('PaginatedList', () => {
  it('should show one page at a time and reset when results change', async () => {
    const records = ref(['one', 'two', 'three', 'four', 'five', 'six'])
    const host = document.createElement('div')
    const app = createApp({
      render: () => h(PaginatedList, { items: records.value, label: 'Results' }, {
        default: ({ items }: { items: string[] }) => h('p', items.join(', ')),
      }),
    })
    app.mount(host)
    try {
      expect(host.querySelector('p')?.textContent).toBe('one, two, three, four, five')
      expect(host.querySelector('nav')?.getAttribute('aria-label')).toBe('Results pagination')
      const buttons = host.querySelectorAll('button')
      expect(buttons[0]!.getAttribute('aria-label')).toBe('Previous page')
      expect(buttons[1]!.getAttribute('aria-label')).toBe('Next page')
      expect(buttons[0]!.disabled).toBe(true)
      buttons[1]!.click()
      await nextTick()
      expect(host.querySelector('p')?.textContent).toBe('six')
      expect(buttons[1]!.disabled).toBe(true)
      records.value = ['new']
      await nextTick()
      expect(host.querySelector('p')?.textContent).toBe('new')
      expect(host.querySelector('nav')).toBeNull()
    } finally {
      app.unmount()
    }
  })

  it('should filter results and return to the first page when the search changes', async () => {
    const records = ['Python', 'SQL', 'Docker', 'AWS', 'Azure', 'Java']
    const host = document.createElement('div')
    const app = createApp({
      render: () => h(PaginatedList, {
        items: records, label: 'Skills', searchBy: (item: unknown) => String(item),
      }, { default: ({ items }: { items: string[] }) => h('p', items.join(', ')) }),
    })
    app.mount(host)
    try {
      host.querySelector<HTMLButtonElement>('[aria-label="Next page"]')!.click()
      await nextTick()
      const input = host.querySelector<HTMLInputElement>('input')!
      input.value = 'a'
      input.dispatchEvent(new Event('input', { bubbles: true }))
      await nextTick()
      expect(host.querySelector('p')?.textContent).toBe('AWS, Azure, Java')
      input.value = 'missing'
      input.dispatchEvent(new Event('input', { bubbles: true }))
      await nextTick()
      expect(host.querySelector('[role="status"]')?.textContent).toContain('No results')
      host.querySelector<HTMLButtonElement>('[aria-label="Clear skills search"]')!.click()
      await nextTick()
      expect(host.querySelector('p')?.textContent).toContain('Python')
      expect(host.querySelector('[aria-live]')?.textContent).toContain('Page 1 of 2')
    } finally {
      app.unmount()
    }
  })
})
