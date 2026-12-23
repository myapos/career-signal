// @vitest-environment jsdom
import { describe, expect, it } from 'vitest'
import type { Provider } from '@/api/types/responses'
import { jobFilterDescription } from '@/features/jobs/utils/jobFilterDescription'
import { emptyQuery } from '@/features/jobs/utils/jobQuery'

describe('job filter description', () => {
  it('should format the active filters shown with the results', () => {
    const filters = jobFilterDescription({
      ...emptyQuery, company: 'A &amp; B', employment_type: 'full_time',
      observed_within_days: '1', provider: 'fictional',
    })
    expect(filters.map(({ value }) => value)).toEqual(['A & B', 'fictional', 'full time', '1 day'])
  })

  it('should label the provider and pluralize observation windows', () => {
    const provider: Provider = {
      provider: 'fictional', attribution: 'Fictional Jobs', provider_url: 'https://example.test',
      status: 'healthy', current_observations: 0, last_success_at: null, retry_at: null, reason: null,
    }
    expect(jobFilterDescription({
      ...emptyQuery, provider: 'fictional', observed_within_days: '7',
    }, [provider])).toEqual([
      { key: 'provider', label: 'Provider', value: 'Fictional Jobs' },
      { key: 'observed_within_days', label: 'Observed within', value: '7 days' },
    ])
  })
})
