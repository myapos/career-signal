import { describe, expect, it } from 'vitest'
import type { Job } from '@/api/types/responses'
import { publishedPay } from '@/features/jobs/utils/publishedPay'

describe('published pay', () => {
  const job: Job = {
    id: 'fixture', title: 'Engineer', company: 'Fictional Labs', stale: false,
    location_text: null, eligibility_text: null, work_policy: 'remote',
    salary_min: '42000', salary_max: '50000', salary_currency: 'EUR', salary_period: 'year',
  }

  it('should format a range or a single amount for equal bounds', () => {
    expect(publishedPay(job, 'en-US')).toBe('42,000–50,000 EUR per year')
    expect(publishedPay({ ...job, salary_max: '42000' }, 'en-US')).toBe('42,000 EUR per year')
  })

  it('should describe one-sided bounds and retain a published zero', () => {
    expect(publishedPay({ ...job, salary_min: null }, 'en-US')).toBe('Up to 50,000 EUR per year')
    expect(publishedPay({ ...job, salary_min: '0', salary_max: null }, 'en-US')).toBe('From 0 EUR per year')
  })

  it('should omit pay when the amount, currency, or period is missing', () => {
    expect(publishedPay({ ...job, salary_min: null, salary_max: null })).toBe('')
    expect(publishedPay({ ...job, salary_currency: null })).toBe('')
    expect(publishedPay({ ...job, salary_period: null })).toBe('')
  })
})
