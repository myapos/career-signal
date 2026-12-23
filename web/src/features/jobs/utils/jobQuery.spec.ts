import { describe, expect, it } from 'vitest'
import { emptyQuery, readJobQuery } from '@/features/jobs/utils/jobQuery'

describe('job query parsing', () => {
  it('should restore supported filters and ignore unrecognized parameters', () => {
    const search = '?q=%20AI%00+Engineer%20&company=A%26B&work_policy=remote&observed_within_days=7&extra=ignore'
    expect(readJobQuery(search)).toEqual({
      ...emptyQuery, q: 'AI Engineer', company: 'A&B', work_policy: 'remote', observed_within_days: '7',
    })
  })

  it('should discard invalid work policies and observation windows', () => {
    expect(readJobQuery('?work_policy=office&observed_within_days=999')).toEqual(emptyQuery)
  })

  it('should limit free text while preserving exact company, role, and eligibility labels', () => {
    const longValue = 'x'.repeat(140)
    const search = new URLSearchParams({
      q: longValue, location: longValue, skill: longValue,
      company: longValue, role: longValue, eligibility: longValue,
    })
    expect(readJobQuery(search.toString())).toEqual({
      ...emptyQuery,
      q: 'x'.repeat(120), location: 'x'.repeat(120), skill: 'x'.repeat(80),
      company: longValue, role: longValue, eligibility: longValue,
    })
  })
})
