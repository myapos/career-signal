import { describe, expect, it } from 'vitest'
import type { SalaryGroup } from '@/api/types/responses'
import { countPublishedPay, observationWindow, salaryJobsUrl } from '@/features/market/utils/marketSalary'

describe('market salary', () => {
  it('should summarize salary coverage and preserve currency and period in the drill-down', () => {
    const group: SalaryGroup = {
      currency: 'EUR', period: 'year', jobs: 8, sources: {},
      oldest_observation: '2026-01-01', latest_observation: '2026-01-02',
      lowest_minimum: null, highest_minimum: null, median_minimum: null,
    }
    const date = new Intl.DateTimeFormat('en-US', { dateStyle: 'medium', timeZone: 'UTC' })
    expect(countPublishedPay()).toBe(0)
    expect(countPublishedPay({ minimum_sample: 5, groups: [group, { ...group, jobs: 2 }] })).toBe(10)
    expect(observationWindow(group, date)).toBe('Jan 1, 2026 – Jan 2, 2026')
    expect(observationWindow({ ...group, latest_observation: group.oldest_observation }, date)).toBe('Jan 1, 2026')
    expect(salaryJobsUrl(group)).toBe('/?salary_currency=EUR&salary_period=year')
  })
})
