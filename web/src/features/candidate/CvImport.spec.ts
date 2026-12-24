// @vitest-environment jsdom
import { createApp, h, ref } from 'vue'
import { afterEach, describe, expect, it, vi } from 'vitest'
import CvImport from '@/features/candidate/CvImport.vue'

describe('CvImport', () => {
  afterEach(() => vi.unstubAllGlobals())

  it.each([
    { action: 'Add selected skills', filename: 'demo.docx', initial: ['SQL'], expected: ['Docker', 'SQL'] },
    { action: 'Add all skills', filename: 'demo.docx', initial: ['SQL', 'Docker'], expected: ['Docker', 'Python', 'SQL'] },
    { action: 'Add all skills', filename: 'demo.odt', initial: ['SQL'], expected: ['Docker', 'Python', 'SQL'] },
  ])('should merge skills into the draft and clear evidence with $action for $filename', async ({ action, filename, initial, expected }) => {
    const skills = ref(initial)
    const fetch = vi.fn().mockResolvedValue(new Response(JSON.stringify({
      skills: [
        { skill: 'Python', line: 1, excerpt: 'Built with Python' },
        { skill: 'Docker', line: 2, excerpt: 'Used Docker' },
      ],
    })))
    vi.stubGlobal('fetch', fetch)
    const root = document.createElement('div')
    document.body.append(root)
    const app = createApp(() => h(CvImport, {
      token: 'token', modelValue: skills.value,
      'onUpdate:modelValue': (value: string[]) => { skills.value = value },
    }))
    app.mount(root)
    try {
      const input = root.querySelector('input')!
      expect(input.accept).toBe('.pdf,.docx,.odt')
      const file = new File(['demo'], filename)
      Object.defineProperty(input, 'files', { value: [file] })
      input.dispatchEvent(new Event('change'))
      await vi.waitFor(() => expect(root.textContent).toContain('Built with Python'))
      expect(fetch.mock.calls[0][1].headers['X-CSRF-Token']).toBe('token')
      expect(fetch.mock.calls[0][1].body).toBe(file)
      expect(skills.value).toEqual(initial)
      expect(Array.from(root.querySelectorAll('strong'), node => node.textContent)).toEqual(['Docker', 'Python'])
      const button = Array.from(root.querySelectorAll('button')).find(item => item.textContent === action)!
      if (action === 'Add selected skills') {
        root.querySelector<HTMLInputElement>('input[type=checkbox]')!.click()
      }
      await vi.waitFor(() => expect(button.disabled).toBe(false))
      button.click()
      expect(skills.value).toEqual(expected)
      await vi.waitFor(() => expect(root.textContent).not.toContain('Built with Python'))
      expect(fetch).toHaveBeenCalledTimes(1)
    } finally {
      app.unmount()
      root.remove()
    }
  })

  it('should show an error icon when the selected file exceeds the size limit', async () => {
    const fetch = vi.fn()
    vi.stubGlobal('fetch', fetch)
    const root = document.createElement('div')
    document.body.append(root)
    const app = createApp(() => h(CvImport, {
      token: 'token',
      modelValue: [],
      'onUpdate:modelValue': () => {},
    }))
    app.mount(root)

    try {
      const input = root.querySelector('input[type=file]')!
      const file = new File(
        [new Uint8Array(2 * 1024 * 1024 + 1)],
        'large.odt',
      )
      Object.defineProperty(input, 'files', { value: [file] })
      input.dispatchEvent(new Event('change'))

      await vi.waitFor(() =>
        expect(root.querySelector('[role=alert]')).toBeTruthy(),
      )
      const alert = root.querySelector<HTMLElement>('[role=alert]')
      expect(alert?.textContent).toContain('file is too large')
      expect(alert?.querySelector('svg[aria-hidden=true]')).toBeTruthy()
      expect(fetch).not.toHaveBeenCalled()
    } finally {
      app.unmount()
      root.remove()
    }
  })
})
