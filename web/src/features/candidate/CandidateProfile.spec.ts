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
    const fetchMock = vi.fn(async (
      input: RequestInfo | URL,
      init?: RequestInit,
    ) => {
      void init
      const path = String(input)
      let body: unknown
      if (path.endsWith('/auth/session')) {
        body = { enabled: false, authenticated: false, csrf_token: null }
      } else if (path.endsWith('/candidate/profile/skills')) {
        body = ['Python', 'SQL']
      } else if (path.endsWith('/candidate/fictional/matches')) {
        body = { matches: [{
          id: 'job-1',
          title: 'Python Engineer',
          company: 'Fictional Company',
          display_source_url: 'https://example.invalid/python',
          attribution: 'Example',
          matched_skills: ['Python'],
          unselected_skills: [],
          target_role_match: true,
          description_skill_priorities: {
            required: { Python: 'required qualifications' },
            preferred: {},
          },
        }] }
      } else if (path.endsWith('/career-guidance')) {
        body = {
          roles: [{
              value: 'family:data-engineer',
              label: 'Data Engineer',
              jobs: 10,
              covered_jobs: 8,
              degraded_jobs: 3,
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
            }, {
              value: 'family:platform-engineer',
              label: 'Platform Engineer',
              jobs: 7,
              covered_jobs: 6,
              degraded_jobs: 0,
              oldest_observation: '2026-02-01T00:00:00Z',
              latest_observation: '2026-12-02T00:00:00Z',
              skills: [{
                label: 'SQL',
                jobs: 2,
                required_jobs: 0,
                preferred_jobs: 0,
                selected: false,
                examples: [],
              }, {
                label: 'Docker',
                jobs: 3,
                required_jobs: 0,
                preferred_jobs: 0,
                selected: false,
                examples: [],
              }],
            }],
          }
      } else if (path.endsWith('/skill-investment')) {
        body = {
          proposed_skill: null,
          proposed_skills: JSON.parse(String(init?.body)).proposed_skills,
          roles: ['family:data-engineer', 'family:platform-engineer'],
          basis: 'current_listings',
          baseline_matches: 2,
          after_matches: 5,
          newly_matching: 3,
          examples: [{
            title: 'New SQL role',
            company: 'Example Co',
            source_url: 'https://example.invalid/new-sql',
            provider_id: 'jobicy',
            observed_at: '2026-12-01T00:00:00Z',
            attribution: 'Jobicy',
          }],
        }
      } else if (path.includes('/career-roles?')) {
        body = path.endsWith('q=Frontend')
          ? [{
              value: 'family:frontend-engineer',
              label: 'Frontend Engineer',
              jobs: 5,
              covered_jobs: 4,
              degraded_jobs: 0,
              oldest_observation: '2026-03-01T00:00:00Z',
              latest_observation: '2026-12-03T00:00:00Z',
            }]
          : path.endsWith('q=Platform')
          ? [{
              value: 'family:platform-engineer',
              label: 'Platform Engineer',
              jobs: 7,
              covered_jobs: 6,
              degraded_jobs: 0,
              oldest_observation: '2026-02-01T00:00:00Z',
              latest_observation: '2026-12-02T00:00:00Z',
            }]
          : [{
              value: 'family:data-engineer',
              label: 'Data Engineer',
              jobs: 10,
              covered_jobs: 8,
              degraded_jobs: 3,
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
      const findMatches = host.querySelector<HTMLButtonElement>('button[aria-label="Find matches"]')!
      const comparePaths = host.querySelector<HTMLButtonElement>('button[aria-label="Compare paths"]')!
      expect(findMatches.closest('.matches-heading')?.querySelector('#job-matches')).toBeTruthy()
      expect(comparePaths.closest('.role-comparison-controls')?.querySelector('input[role="combobox"]'))
        .toBeTruthy()
      expect(findMatches.disabled).toBe(true)
      expect(comparePaths.disabled).toBe(true)
      for (const action of [findMatches, comparePaths]) {
        expect(action.querySelector('svg[aria-hidden="true"]')).toBeTruthy()
        expect(action.classList.contains('plain')).toBe(true)
        expect(action.closest('.icon-control')?.querySelector('.tooltip')?.textContent)
          .toBe(action.getAttribute('aria-label'))
      }
      host.querySelector<HTMLInputElement>('.evidence input[value="Python"]')!.click()
      await nextTick()
      expect(findMatches.disabled).toBe(false)
      expect(comparePaths.disabled).toBe(true)
      findMatches.click()
      await vi.waitFor(() => expect(host.textContent).toContain('Showing 1 matching job'))
      expect(host.textContent).toContain('Search only the loaded matches')
      const explanation = host.querySelector<HTMLDetailsElement>('.match-explanation')!
      expect(explanation.querySelector('summary')?.textContent).toBe('Why this match?')
      expect(explanation.textContent).toContain(
        'Profile-selected skills mentioned: Python.',
      )
      expect(explanation.textContent).toContain(
        'The listing labels these skills as required: Python.',
      )
      expect(explanation.textContent).toContain(
        'not a qualification assessment',
      )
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
        expect(host.querySelector('[role="option"]')?.textContent)
          .toContain('3 from degraded providers')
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
      search.value = 'Platform'
      search.dispatchEvent(new Event('input', { bubbles: true }))
      await vi.waitFor(() => {
        expect(host.querySelector('[role="option"]')?.textContent)
          .toContain('Platform Engineer')
      })
      host.querySelector<HTMLElement>('[role="option"]')!.click()
      await vi.waitFor(() => {
        expect(search.parentElement!.querySelector('.selected-tags')?.textContent)
          .toContain('Data Engineer')
        expect(search.parentElement!.querySelector('.selected-tags')?.textContent)
          .toContain('Platform Engineer')
      })
      expect(comparePaths.disabled).toBe(false)
      comparePaths.click()
      await vi.waitFor(() => {
        expect(host.querySelectorAll('.career-paths h3')).toHaveLength(2)
      })
      const skillSearches = host.querySelectorAll<HTMLInputElement>(
        '.career-paths input[type="search"]',
      )
      expect(skillSearches).toHaveLength(2)
      skillSearches[0]!.value = 'missing'
      skillSearches[0]!.dispatchEvent(new Event('input', { bubbles: true }))
      await nextTick()
      expect(host.querySelectorAll('.career-paths [role="status"]')[0]?.textContent)
        .toContain('No results match')
      expect(host.querySelectorAll('.career-paths > li')[1]?.textContent)
        .toContain('Platform Engineer')
      skillSearches[0]!.value = 'sql'
      skillSearches[0]!.dispatchEvent(new Event('input', { bubbles: true }))
      await nextTick()
      expect(host.querySelector('.career-paths a')?.getAttribute('href'))
        .toBe('https://example.invalid/job')
      const layout = host.querySelector('.career-comparison-layout')!
      const paths = layout.querySelector('.career-comparison-paths')!
      const resultPanel = layout.querySelector('.career-comparison-result')!
      expect(paths.parentElement).toBe(resultPanel.parentElement)
      expect(paths.querySelectorAll('.career-paths h3')).toHaveLength(2)
      expect(resultPanel.textContent).toContain('Select the compare icons beside one or more skills')

      expect(host.querySelector('.career-paths')?.textContent).toContain('SQL')
      expect(host.querySelector('.career-paths h3')?.textContent)
        .toBe('Data Engineer')
      expect(host.querySelector('.career-paths > li')?.textContent)
        .toContain('3 came from degraded providers')
      expect(host.querySelector('.career-paths a')?.getAttribute('href'))
        .toBe('https://example.invalid/job')
      const sqlButtons = host.querySelectorAll<HTMLButtonElement>(
        'button[aria-label="Select SQL for comparison"]',
      )
      expect(sqlButtons).toHaveLength(2)
      sqlButtons[0]!.click()
      await nextTick()
      expect(Array.from(sqlButtons, button => button.getAttribute('aria-pressed')))
        .toEqual(['true', 'true'])
      expect(sqlButtons[0]?.querySelector('svg.lucide-check')).toBeTruthy()
      host.querySelector<HTMLButtonElement>('button[aria-label="Select Docker for comparison"]')!.click()
      await vi.waitFor(() => {
        expect(resultPanel.querySelector('.skill-investment-result')?.textContent)
          .toContain('3 newly matching jobs')
        expect(resultPanel.querySelector('.skill-investment-result')?.textContent)
          .toContain('Target roles: Data Engineer')
      })
      expect(resultPanel.querySelector('[aria-label="Proposed skills"]')?.textContent)
        .toContain('SQL')
      expect(resultPanel.querySelector('[aria-label="Proposed skills"]')?.textContent)
        .toContain('Docker')
      expect(host.querySelector('.skill-investment-result a')?.getAttribute('href'))
        .toBe('https://example.invalid/new-sql')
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
            roles: ['family:data-engineer', 'family:platform-engineer'],
          }),
        }),
      )
      const investmentBody = fetchMock.mock.calls.filter(([input]) =>
        String(input).endsWith('/skill-investment'),
      ).at(-1)?.[1]?.body
      expect(JSON.parse(String(investmentBody))).toEqual({
        skills: ['Python'],
        roles: ['family:data-engineer', 'family:platform-engineer'],
        work_policy: null,
        target_seniority: null,
        eligibility: null,
        experience_years: null,
        employment_type: null,
        proposed_skills: ['SQL', 'Docker'],
      })
      resultPanel.querySelector<HTMLButtonElement>('button[aria-label="Remove SQL from comparison"]')!.click()
      await nextTick()
      expect(document.activeElement).toBe(resultPanel)
      expect(Array.from(sqlButtons, button => button.getAttribute('aria-pressed')))
        .toEqual(['false', 'false'])
      expect(resultPanel.querySelector('[aria-label="Proposed skills"]')?.textContent)
        .not.toContain('SQL')
      expect(host.querySelector('button[aria-label="Clear all target role titles"]')).toBeNull()
      search.value = 'Frontend'
      search.dispatchEvent(new Event('input', { bubbles: true }))
      await vi.waitFor(() => {
        expect(host.querySelector('[role="option"]')?.textContent)
          .toContain('Frontend Engineer')
      })
      host.querySelector<HTMLElement>('[role="option"]')!.click()
      await nextTick()
      const clearRoles = host.querySelector<HTMLButtonElement>(
        'button[aria-label="Clear all target role titles"]',
      )!
      expect(clearRoles.closest('.role-comparison-action'))
        .toBe(comparePaths.closest('.role-comparison-action'))
      expect(clearRoles.closest('.icon-control')?.querySelector('.tooltip')?.textContent)
        .toBe('Clear all target role titles')
      clearRoles.click()
      await nextTick()
      expect(search.parentElement!.querySelector('.selected-tags')).toBeNull()
      expect(document.activeElement).toBe(host.querySelector('#career-guidance-title'))
      expect(comparePaths.disabled).toBe(true)
      expect(host.querySelector('.skill-investment-result')).toBeNull()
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
