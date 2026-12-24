// @vitest-environment jsdom
import { createApp, h, nextTick, ref } from 'vue'
import { afterEach, describe, expect, it } from 'vitest'
import ChipSelect from '@/shared/ChipSelect.vue'

describe('ChipSelect', () => {
  const host = document.createElement('div')
  let app: ReturnType<typeof createApp>
  afterEach(() => {
    app.unmount()
    host.remove()
  })

  function mount(options: string[]) {
    const query = ref('')
    const selected = ref<string[]>([])
    document.body.append(host)
    app = createApp({
      render: () => h(ChipSelect<string>, {
        title: 'Search', placeholder: 'Type', clearLabel: 'Clear', clearAllLabel: 'Clear all skills',
        onClearAll: () => { selected.value = [] },
        options, selected: selected.value, limit: 1,
        modelValue: query.value,
        'onUpdate:modelValue': (value: string) => { query.value = value },
        onSelect: (item: string) => { selected.value.push(item) },
        onRemove: (item: string) => { selected.value = selected.value.filter((value) => value !== item) },
      }),
    })
    app.mount(host)
    const input = host.querySelector('input')!
    input.focus()
    return { input, selected }
  }

  it('should offer clear all from three chips and preserve the search text', async () => {
    const { input, selected } = mount(['SQL', 'Python', 'Vue'])
    const clear = () => host.querySelector<HTMLButtonElement>('[aria-label="Clear all skills"]')
    selected.value = ['SQL', 'Python']
    await nextTick()
    expect(clear()).toBeNull()
    selected.value.push('Vue')
    input.value = 'java'
    input.dispatchEvent(new Event('input'))
    await nextTick()
    clear()!.click()
    await nextTick()
    expect(selected.value).toEqual([])
    expect(input.value).toBe('java')
    expect(clear()).toBeNull()
  })

  it('should require a specific choice for ambiguous input and prefer exact matches', async () => {
    const { input, selected } = mount(['JavaScript', 'Java'])
    for (const term of ['jav', 'java']) {
      input.value = term
      input.dispatchEvent(new Event('input'))
      await nextTick()
      input.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter' }))
      await nextTick()
      expect(selected.value).toEqual(term === 'jav' ? [] : ['Java'])
    }
    expect(input.value).toBe('')
    expect(input.getAttribute('aria-expanded')).toBe('false')
  })

  it('should support keyboard navigation, enforce the limit and remove a chip', async () => {
    const { input, selected } = mount(['Data', 'Platform'])
    await nextTick()
    input.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowUp' }))
    input.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter' }))
    await nextTick()
    expect(selected.value).toEqual(['Platform'])
    input.click()
    await nextTick()
    host.querySelector<HTMLElement>('[role="option"]')!.click()
    expect(selected.value).toEqual(['Platform'])
    host.querySelector<HTMLButtonElement>('[aria-label="Remove Platform"]')!.click()
    expect(selected.value).toEqual([])
    input.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }))
    await nextTick()
    expect(input.getAttribute('aria-expanded')).toBe('false')
  })
})
