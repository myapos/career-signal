// @vitest-environment jsdom
import { ref } from 'vue'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { emptyQuery } from '@/features/jobs/utils/jobQuery'
import type { JobQuery } from '@/features/jobs/types/jobQuery'
import { useJobBrowserActions } from '@/features/jobs/utils/useJobBrowserActions'

describe('job browser actions', () => {
  afterEach(() => {
    document.body.replaceChildren()
    window.history.replaceState(null, '', '/')
  })

  it('should return focus to the job button or to the heading if the button disappears', async () => {
    const heading = document.createElement('h2')
    heading.tabIndex = -1
    const button = document.createElement('button')
    document.body.append(heading, button)
    const actions = useJobBrowserActions(ref(heading), ref(emptyQuery), vi.fn(), vi.fn())
    button.addEventListener('click', (event) => actions.openDetails('fixture', event))
    button.click()
    expect(actions.selectedJob.value).toBe('fixture')
    await actions.closeDetails()
    expect(document.activeElement).toBe(button)
    button.click()
    button.remove()
    await actions.closeDetails()
    expect(document.activeElement).toBe(heading)
  })

  it('should update the shareable search URL and focus only after successful pagination', async () => {
    const heading = document.createElement('h2')
    heading.tabIndex = -1
    document.body.append(heading)
    const query = ref(emptyQuery)
    const loadJobs = vi.fn().mockResolvedValueOnce(false).mockResolvedValueOnce(true)
    const apply = vi.fn(async (filters: JobQuery) => {
      query.value = filters
      return true
    })
    const actions = useJobBrowserActions(ref(heading), query, loadJobs, apply)
    actions.search({ ...emptyQuery, company: 'A & B' })
    expect(new URLSearchParams(location.search).get('company')).toBe('A & B')
    await actions.changePage(25)
    expect(document.activeElement).not.toBe(heading)
    await actions.changePage(25)
    expect(document.activeElement).toBe(heading)
    await actions.clearFilters()
    expect(location.search).toBe('')
  })
})
