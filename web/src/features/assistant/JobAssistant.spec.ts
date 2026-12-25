// @vitest-environment jsdom
import { createApp, nextTick } from 'vue'
import { afterEach, describe, expect, it, vi } from 'vitest'
import * as api from '@/api/client'
import JobAssistant from '@/features/assistant/JobAssistant.vue'

describe('job assistant panel', () => {
  afterEach(() => vi.restoreAllMocks())

  it('should submit on Enter and preserve Shift+Enter for a newline', async () => {
    const post = vi.spyOn(api, 'postJson').mockResolvedValue({
      filters: { query: '', skill: '', location: '', role_family: '', eligibility: '', work_policy: '', unsupported: [] },
      jobs: [], total: 0, provider: 'cloudflare_workers_ai',
      model: '@cf/google/gemma-4-26b-a4b-it',
    })
    const host = document.createElement('div')
    document.body.appendChild(host)
    const app = createApp(JobAssistant)
    app.mount(host)
    try {
      host.querySelector<HTMLButtonElement>('[aria-label="Open job search assistant"]')!.click()
      await nextTick()
      const question = host.querySelector<HTMLTextAreaElement>('textarea')!
      question.value = 'Remote Python jobs in France'
      question.dispatchEvent(new Event('input', { bubbles: true }))
      host.querySelector<HTMLInputElement>('input[type="checkbox"]')!.click()
      await nextTick()

      const enter = new KeyboardEvent('keydown', {
        key: 'Enter',
        bubbles: true,
        cancelable: true,
      })
      question.dispatchEvent(enter)
      expect(enter.defaultPrevented).toBe(true)
      await vi.waitFor(() => expect(post).toHaveBeenCalledOnce())

      const shiftEnter = new KeyboardEvent('keydown', {
        key: 'Enter',
        shiftKey: true,
        bubbles: true,
        cancelable: true,
      })
      question.dispatchEvent(shiftEnter)
      expect(shiftEnter.defaultPrevented).toBe(false)
      expect(host.textContent).toContain(
        'Press Enter to search; use Shift+Enter for a new line.',
      )
    } finally {
      app.unmount()
      host.remove()
    }
  })

  it('should navigate questions at line boundaries without losing a draft', async () => {
    vi.spyOn(api, 'postJson').mockResolvedValue({
      filters: { query: '', skill: '', location: '', role_family: '', eligibility: '', work_policy: '', unsupported: [] },
      jobs: [], total: 0, provider: 'openrouter', model: 'example:free',
    })
    const host = document.createElement('div')
    document.body.appendChild(host)
    const app = createApp(JobAssistant)
    app.mount(host)
    try {
      host.querySelector<HTMLButtonElement>('[aria-label="Open job search assistant"]')!.click()
      await nextTick()
      const field = host.querySelector<HTMLTextAreaElement>('textarea')!
      host.querySelector<HTMLInputElement>('input[type="checkbox"]')!.click()
      for (const text of ['First question', 'Second question']) {
        field.value = text
        field.dispatchEvent(new Event('input', { bubbles: true }))
        await nextTick()
        field.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true, cancelable: true }))
        await vi.waitFor(() => expect(host.textContent).toContain(text))
      }

      field.value = 'draft first line\ndraft second line'
      field.dispatchEvent(new Event('input', { bubbles: true }))
      field.setSelectionRange(field.value.length, field.value.length)
      const upInside = new KeyboardEvent('keydown', { key: 'ArrowUp', bubbles: true, cancelable: true })
      field.dispatchEvent(upInside)
      expect(upInside.defaultPrevented).toBe(false)
      expect(field.value).toBe('draft first line\ndraft second line')

      field.setSelectionRange(0, 0)
      const up = new KeyboardEvent('keydown', { key: 'ArrowUp', bubbles: true, cancelable: true })
      field.dispatchEvent(up)
      await nextTick()
      expect(up.defaultPrevented).toBe(true)
      expect(field.value).toBe('Second question')
      field.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowUp', bubbles: true, cancelable: true }))
      await nextTick()
      expect(field.value).toBe('First question')
      field.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowDown', bubbles: true, cancelable: true }))
      await nextTick()
      expect(field.value).toBe('Second question')
      field.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowDown', bubbles: true, cancelable: true }))
      await nextTick()
      expect(field.value).toBe('draft first line\ndraft second line')

      field.setSelectionRange(0, 0)
      const shiftUp = new KeyboardEvent('keydown', { key: 'ArrowUp', shiftKey: true, bubbles: true, cancelable: true })
      field.dispatchEvent(shiftUp)
      expect(shiftUp.defaultPrevented).toBe(false)
      expect(field.value).toBe('draft first line\ndraft second line')
    } finally {
      app.unmount()
      host.remove()
    }
  })

  it('should disclose cloud use and show attributed links from search results', async () => {
    const post = vi.spyOn(api, 'postJson').mockResolvedValue({
      filters: { query: '', skill: 'Python', location: '', role_family: '', eligibility: 'Greece', work_policy: 'remote', unsupported: [] },
      jobs: [{ id: '1', title: 'Engineer', company: 'Example', location_text: 'Greece',
        work_policy: 'remote', observed_at: null, display_provider_id: 'Example Feed',
        display_source_url: 'https://example.test/jobs/1', stale: false }],
      total: 1, provider: 'openrouter', model: 'example:free',
      fallback_reason: 'The first free model was busy.',
    })
    const host = document.createElement('div')
    document.body.appendChild(host)
    const app = createApp(JobAssistant)
    app.mount(host)
    try {
      host.querySelector<HTMLButtonElement>('[aria-label="Open job search assistant"]')!.click()
      await nextTick()
      expect(host.textContent).toContain('configured cloud AI provider')
      expect(host.textContent).toContain('another provider when needed')
      const question = host.querySelector<HTMLTextAreaElement>('textarea')!
      const search = host.querySelector<HTMLButtonElement>('[aria-label="Search jobs"]')!
      const clear = host.querySelector<HTMLButtonElement>('[aria-label="Clear conversation"]')!
      const consents = host.querySelectorAll<HTMLInputElement>('input[type=checkbox]')
      const consent = consents[0]
      expect(consents).toHaveLength(1)
      expect(search.closest('.actions')).toBe(clear.closest('.actions'))
      expect(search.closest('.icon-control')?.nextElementSibling).toBe(clear.closest('.icon-control'))
      expect(clear.classList.contains('delete-action')).toBe(true)
      expect(search.disabled).toBe(true)
      expect(clear.disabled).toBe(true)
      expect(document.activeElement).toBe(question)
      question.value = 'Remote Python jobs'
      question.dispatchEvent(new Event('input'))
      consent.click()
      await nextTick()
      expect(search.disabled).toBe(false)
      search.click()
      await vi.waitFor(() => expect(host.textContent).toContain('1 matching stored listings'))
      expect(consent.checked).toBe(true)
      expect(post.mock.calls[0][1]).toMatchObject({
        cloud_approved: true,
      })
      expect(host.querySelector('a')?.getAttribute('href')).toBe('https://example.test/jobs/1')
      expect(host.textContent).toContain('Example Feed')
      expect(host.textContent).toContain('applicant eligibility: Greece')
      expect(host.textContent).toContain('exact provider-reported regions')
      expect(host.textContent).toContain('example:free')
      expect(host.textContent).toContain('The first free model was busy.')
      expect(clear.disabled).toBe(false)
      clear.click()
      await nextTick()
      expect(host.textContent).not.toContain('Engineer at Example')
      expect(clear.disabled).toBe(true)
      expect(consent.checked).toBe(true)
      question.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }))
      await nextTick()
      await nextTick()
      expect(document.activeElement?.getAttribute('aria-label')).toBe('Open job search assistant')
    } finally {
      app.unmount()
      host.remove()
    }
  })

  it('should show applied role-family and geographic filters accurately', async () => {
    vi.spyOn(api, 'postJson').mockResolvedValue({
      filters: {
        query: '', skill: '', location: 'France',
        role_family: 'family:frontend-engineer', eligibility: 'Greece',
        work_policy: 'remote', unsupported: ['visa sponsorship'],
      },
      jobs: [], total: 0, provider: 'openrouter', model: 'example:free',
    })
    const host = document.createElement('div')
    document.body.appendChild(host)
    const app = createApp(JobAssistant)
    app.mount(host)
    try {
      host.querySelector<HTMLButtonElement>('[aria-label="Open job search assistant"]')!.click()
      await nextTick()
      host.querySelector<HTMLTextAreaElement>('textarea')!.value =
        'Find remote frontend engineering jobs in France; can I work from Greece and get visa sponsorship?'
      host.querySelector<HTMLTextAreaElement>('textarea')!.dispatchEvent(
        new Event('input', { bubbles: true }),
      )
      host.querySelector<HTMLInputElement>('input[type="checkbox"]')!.click()
      await nextTick()
      host.querySelector<HTMLButtonElement>('[aria-label="Search jobs"]')!.click()
      await vi.waitFor(() => expect(host.textContent).toContain('0 matching stored listings'))
      expect(host.textContent).toContain('role family: frontend engineer')
      expect(host.textContent).toContain('listing location: France')
      expect(host.textContent).toContain('applicant eligibility: Greece')
      expect(host.textContent).toContain('Could not filter by: visa sponsorship.')
      expect(host.textContent).toContain('Listing location and applicant eligibility are separate constraints')
      expect(host.textContent).not.toContain('not all search criteria are supported')
    } finally {
      app.unmount()
      host.remove()
    }
  })
})
