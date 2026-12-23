import { afterEach, beforeEach, describe, expect, it, type MockInstance, vi } from 'vitest'
import * as api from '@/api/client'
import type { JobPage } from '@/api/types/responses'
import { emptyQuery } from '@/features/jobs/utils/jobQuery'
import { useJobBrowser } from '@/features/jobs/utils/useJobBrowser'

const emptyPage: JobPage = { jobs: [], total: 0, next_offset: null }
const firstPage: JobPage = {
  total: 26,
  next_offset: 25,
  jobs: [{
    id: 'fictional-job',
    title: 'Engineer',
    company: 'Fictional Labs',
    stale: false,
    location_text: 'Athens',
    eligibility_text: 'Greece',
    work_policy: 'remote',
    salary_currency: null,
    salary_period: null,
    salary_max: null,
    salary_min: null,
  }],
}

describe('useJobBrowser', () => {
  let getPage: MockInstance<typeof api.get>

  beforeEach(() => {
    getPage = vi.spyOn(api, 'get').mockRejectedValue(new Error('Unexpected API request'))
  })
  afterEach(() => {
    getPage.mockRestore()
    vi.useRealTimers()
  })

  function requestParams() {
    const request = getPage.mock.lastCall?.[0]
    return new URLSearchParams(request?.split('?')[1])
  }

  it('should load URL filters and omit unset numeric parameters', async () => {
    getPage.mockResolvedValue(emptyPage)
    const browser = useJobBrowser('?company=Fictional+Labs&eligibility=Greece')
    expect(browser.canClear.value).toBe(true)

    await expect(browser.loadJobs()).resolves.toBe(true)

    const params = requestParams()
    expect(params.get('company')).toBe('Fictional Labs')
    expect(params.get('eligibility')).toBe('Greece')
    expect(params.get('limit')).toBe('25')
    expect(params.has('observed_within_days')).toBe(false)
    expect(params.has('salary_minimum')).toBe(false)
    expect(browser.displayedQuery.value.company).toBe('Fictional Labs')
  })

  it('should keep visible results during loading and preserve them after a failed page request', async () => {
    vi.useFakeTimers()
    getPage.mockResolvedValueOnce(firstPage).mockRejectedValueOnce(new Error('Unavailable'))
    const browser = useJobBrowser('?q=engineer')
    await browser.loadJobs()

    const next = browser.loadJobs(25)
    expect(browser.jobsLoading.value).toBe(true)
    expect(browser.page.value).toEqual(firstPage)
    expect(requestParams().get('offset')).toBe('25')
    await vi.advanceTimersByTimeAsync(220)
    await expect(next).resolves.toBe(false)

    expect(browser.jobsLoading.value).toBe(false)
    expect(browser.jobsError.value).toBe('Unavailable')
    expect(browser.offset.value).toBe(0)
    expect(browser.requestedOffset.value).toBe(25)
    expect(browser.displayedQuery.value.q).toBe('engineer')
    expect(browser.page.value).toEqual(firstPage)

    getPage.mockResolvedValueOnce(emptyPage)
    const retry = browser.loadJobs(browser.requestedOffset.value)
    await vi.advanceTimersByTimeAsync(220)
    await expect(retry).resolves.toBe(true)
    expect(browser.offset.value).toBe(25)
    expect(browser.jobsError.value).toBeUndefined()
  })

  it('should ignore a superseded response and reset pagination when filters change', async () => {
    let finishPrevious!: (page: JobPage) => void
    getPage.mockImplementationOnce(() => new Promise((resolve) => {
      finishPrevious = resolve
    })).mockResolvedValue(emptyPage)
    const browser = useJobBrowser('?q=old')
    const previous = browser.loadJobs(25)

    await browser.applyQuery({ ...emptyQuery, q: ' new ', salary_minimum: '45000' })
    expect(requestParams().get('q')).toBe('new')
    expect(requestParams().get('salary_minimum')).toBe('45000')
    expect(requestParams().get('offset')).toBe('0')

    finishPrevious(firstPage)
    await expect(previous).resolves.toBe(false)
    expect(browser.page.value).toEqual(emptyPage)
    expect(browser.displayedQuery.value.q).toBe('new')
    expect(browser.offset.value).toBe(0)

    await browser.applyQuery(emptyQuery)
    expect(browser.canClear.value).toBe(false)
    expect(browser.displayedQuery.value).toEqual(emptyQuery)
  })
})
