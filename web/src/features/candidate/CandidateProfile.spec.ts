// @vitest-environment jsdom
import { createApp, nextTick } from 'vue'
import { afterEach, describe, expect, it, vi } from 'vitest'
import CandidateProfile from '@/features/candidate/CandidateProfile.vue'

describe('CandidateProfile career guidance', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
  })

  it('should compare a target role and render linked skill evidence', async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const path = String(input)
      let body: unknown
      if (path.endsWith('/auth/session')) {
        body = { enabled: false, authenticated: false, csrf_token: null }
      } else if (path.endsWith('/candidate/profile/skills')) {
        body = ['Python', 'SQL']
      } else if (path.endsWith('/career-guidance')) {
        body = {
            roles: [{
              value: 'family:data-engineer',
              label: 'Data Engineer',
              jobs: 10,
              covered_jobs: 8,
              oldest_observation: '2026-01-01T00:00:00Z',
              latest_observation: '2026-12-01T00:00:00Z',
              skills: [{
                label: 'SQL',
                jobs: 5,
                required_jobs: 3,
                preferred_jobs: 0,
                selected: false,
                examples: [{
                  title: 'Data role listing',
                  source_url: 'https://example.invalid/job',
                  provider_id: 'jobicy',
                  observed_at: '2026-12-01T00:00:00Z',
                  attribution: 'Jobicy',
                }],
              }],
            }],
          }
      } else if (path.includes('/career-roles?')) {
        body = [{
              value: 'family:data-engineer',
              label: 'Data Engineer',
              jobs: 10,
              covered_jobs: 8,
              oldest_observation: '2026-01-01T00:00:00Z',
              latest_observation: '2026-12-01T00:00:00Z',
            }]
      } else {
        body = {
              source: 'fictional-cv-v1.docx',
              review_status: 'needs_review',
              skills: [{ skill: 'Python', line: 1, excerpt: 'Skills: Python' }],
            }
      }
      return new Response(JSON.stringify(body), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      })
    })
    vi.stubGlobal('fetch', fetchMock)
    const host = document.createElement('div')
    document.body.append(host)
    const app = createApp(CandidateProfile)
    app.mount(host)

    try {
      await vi.waitFor(() => {
        expect(host.querySelector('input[type=file]')).toBeNull()
        expect(host.querySelector('.evidence input[value="Python"]')).toBeTruthy()
      })
      host.querySelector<HTMLInputElement>('.evidence input[value="Python"]')!.click()
      const search = host.querySelector<HTMLInputElement>(
        '.career-guidance input[role="combobox"]',
      )!
      expect(
        host.querySelector('.career-guidance .select-heading label')?.textContent,
      ).toBe('Search target role titles')
      search.focus()
      await vi.waitFor(() => {
        expect(search.getAttribute('aria-expanded')).toBe('true')
      })
      await vi.waitFor(() => {
        expect(host.querySelector('[role="option"]')?.textContent)
          .toContain('Data Engineer')
      })
      search.value = 'Data'
      search.dispatchEvent(new Event('input', { bubbles: true }))
      search.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true }))
      await vi.waitFor(() => {
        expect(search.parentElement!.querySelector('.selected-tags')?.textContent).toContain('Data Engineer')
      })
      expect(search.value).toBe('')
      expect(search.getAttribute('aria-expanded')).toBe('false')
      search.parentElement!.querySelector<HTMLButtonElement>('[aria-label="Remove Data Engineer"]')!.click()
      await nextTick()
      expect(search.parentElement!.querySelector('.selected-tags')).toBeNull()
      search.value = 'Data'
      search.dispatchEvent(new Event('input', { bubbles: true }))
      await vi.waitFor(() => {
        expect(fetchMock).toHaveBeenCalledWith(
          '/api/v1/candidate/fictional/career-roles?q=Data',
          undefined,
        )
        expect(host.querySelector('[role="option"]')?.textContent)
          .toContain('Data Engineer')
      })
      host.querySelector<HTMLElement>('[role="option"]')!.click()
      await vi.waitFor(() => {
        expect(search.parentElement!.querySelector('.selected-tags')?.textContent)
          .toContain('Data Engineer')
        expect(search.value).toBe('')
        expect(search.parentElement!.querySelector('.selected-tags button')?.getAttribute('aria-label'))
          .toBe('Remove Data Engineer')
        expect(
          search.parentElement!.querySelector('.selected-tags button')
            ?.closest('.selection-chip'),
        )
          .toBeTruthy()
      })
      Array.from(host.querySelectorAll('button'))
        .find((button) => button.textContent?.trim() === 'Compare paths')!
        .click()
      await vi.waitFor(() => {
        expect(host.querySelector('.career-paths')).toBeTruthy()
      })

      expect(host.querySelector('.career-paths')?.textContent).toContain('SQL')
      expect(host.querySelector('.career-paths h3')?.textContent)
        .toBe('Data Engineer')
      expect(host.querySelector('.career-paths a')?.getAttribute('href'))
        .toBe('https://example.invalid/job')
      expect(fetchMock).toHaveBeenCalledWith(
        '/api/v1/candidate/fictional/career-roles?q=Data',
        undefined,
      )
      expect(fetchMock).toHaveBeenCalledWith(
        '/api/v1/candidate/fictional/career-guidance',
        expect.objectContaining({
          method: 'POST',
          body: JSON.stringify({
            skills: ['Python'],
            roles: ['family:data-engineer'],
          }),
        }),
      )
    } finally {
      app.unmount()
      host.remove()
    }
  })
  it('should save only reviewed structured fields for an authenticated account', async () => {
    const savedProfile = {
      skills: ['SQL'],
      experience: '',
      experience_years: null,
      seniority: '',
      domain: '',
      goals: 'Explore data roles',
      location: '',
      work_policy: '',
      employment_type: '',
    }
    const fetchMock = vi.fn(async (
      input: RequestInfo | URL,
      init?: RequestInit,
    ) => {
      const path = String(input)
      let body: unknown
      if (path.endsWith('/auth/session')) {
        body = { enabled: true, authenticated: true, csrf_token: 'csrf-token' }
      } else if (path.endsWith('/auth/logout')) {
        return new Response(null, { status: 204 })
      } else if (path.endsWith('/candidate/profile') && init?.method === 'PUT') {
        body = savedProfile
      } else if (path.endsWith('/candidate/profile')) {
        body = null
      } else if (path.endsWith('/candidate/profile/skills')) {
        body = ['Python', 'SQL']
      } else {
        body = {
          source: 'fictional-cv-v1.docx',
          review_status: 'needs_review',
          skills: [{ skill: 'Python', line: 1, excerpt: 'Skills: Python' }],
        }
      }
      return new Response(JSON.stringify(body), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      })
    })
    vi.stubGlobal('fetch', fetchMock)
    const host = document.createElement('div')
    document.body.append(host)
    const onSignedOut = vi.fn()
    const app = createApp(CandidateProfile, { onSignedOut })
    app.mount(host)

    try {
      await vi.waitFor(() => {
        expect(host.querySelector('button[aria-label="Save profile"] svg')).toBeTruthy()
        expect(host.querySelector('input[aria-label="Choose a CV"]')).toBeTruthy()
      })
      const skillInput = host.querySelector<HTMLInputElement>(
        '.skill-search-control input',
      )!
      skillInput.parentElement!.click()
      await nextTick()
      expect(document.activeElement).toBe(skillInput)
      expect(skillInput.getAttribute('aria-expanded')).toBe('true')
      skillInput.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowDown' }))
      await nextTick()
      expect(skillInput.getAttribute('aria-activedescendant')).toBeTruthy()
      skillInput.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }))
      await nextTick()
      expect(skillInput.getAttribute('aria-expanded')).toBe('false')
      skillInput.value = 'sq'
      skillInput.dispatchEvent(new Event('input', { bubbles: true }))
      skillInput.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true }))
      await nextTick()
      await vi.waitFor(() => expect(skillInput.value).toBe(''))
      const remove = skillInput.parentElement!.querySelector<HTMLButtonElement>('[aria-label="Remove SQL"]')!
      expect(remove.closest('.selection-chip')?.textContent).toContain('SQL')
      remove.click()
      await nextTick()
      expect(skillInput.parentElement!.querySelector('.selection-chip')).toBeNull()
      expect(skillInput.value).toBe('')
      skillInput.value = 'SQL'
      skillInput.dispatchEvent(new Event('input', { bubbles: true }))
      await nextTick()
      expect(host.querySelector('[aria-label="Add skill"]')).toBeNull()
      host.querySelector<HTMLElement>('.skill-search-control [role="option"]')!.click()
      await nextTick()
      expect(skillInput.getAttribute('aria-expanded')).toBe('false')
      const goals = Array.from(host.querySelectorAll('label'))
        .find((label) => label.textContent?.includes('Career goals'))
        ?.querySelector('textarea')
      goals!.value = 'Explore data roles'
      goals!.dispatchEvent(new Event('input', { bubbles: true }))
      host.querySelector<HTMLButtonElement>('button[aria-label="Save profile"]')!.click()

      await vi.waitFor(() => {
        expect(host.textContent).toContain('Your profile was saved.')
        expect(host.querySelector('.save-confirmation[role="status"] svg[aria-hidden="true"]')).toBeTruthy()
      })
      const saveCall = fetchMock.mock.calls.find(([path, init]) =>
        String(path).endsWith('/candidate/profile') && init?.method === 'PUT',
      )
      expect(saveCall?.[1]?.headers).toEqual(expect.objectContaining({
        'X-CSRF-Token': 'csrf-token',
      }))
      expect(JSON.parse(String(saveCall?.[1]?.body))).toEqual(savedProfile)
      expect(String(saveCall?.[1]?.body)).not.toContain('fictional-cv-v1.docx')
      host.querySelector<HTMLButtonElement>('button[aria-label="Sign out"]')?.click()
      await vi.waitFor(() => expect(onSignedOut).toHaveBeenCalledOnce())
    } finally {
      app.unmount()
      host.remove()
    }
  })
})
