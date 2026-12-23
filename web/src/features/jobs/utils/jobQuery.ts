import type { JobQuery } from '@/features/jobs/types/jobQuery'

export const jobFilterLabels = {
  q: 'Search',
  company: 'Company',
  role: 'Role title',
  role_family: 'Role group',
  skill: 'Skill mention',
  skill_with: 'Also mentions skill',
  location: 'Location',
  eligibility: 'Eligible locations',
  provider: 'Provider',
  work_policy: 'Work policy',
  seniority: 'Seniority',
  employment_type: 'Employment type',
  observed_within_days: 'Observed within',
  salary_minimum: 'Minimum pay',
  salary_currency: 'Currency',
  salary_period: 'Pay period',
}

export const emptyQuery: JobQuery = {
  q: '',
  company: '',
  role: '',
  role_family: '',
  skill: '',
  skill_with: '',
  location: '',
  eligibility: '',
  provider: '',
  work_policy: '',
  seniority: '',
  employment_type: '',
  observed_within_days: '',
  salary_minimum: '',
  salary_currency: '',
  salary_period: '',
}

export const salaryPeriods = ['hour', 'day', 'week', 'month', 'year']

export function readJobQuery(search: string): JobQuery {
  const params = new URLSearchParams(search)
  const query = { ...emptyQuery }
  for (const key of Object.keys(query) as (keyof JobQuery)[]) {
    const value = params.get(key)?.replaceAll('\0', '').trim() ?? ''
    if (key === 'work_policy' && !['remote', 'hybrid', 'onsite', 'unknown'].includes(value)) continue
    if (key === 'observed_within_days' && !['1', '7', '30', '90'].includes(value)) continue
    query[key] = key === 'company' || key === 'role' || key === 'role_family' || key === 'eligibility' ? value : value.slice(0, key === 'q' || key === 'location' ? 120 : 80)
  }
  return query
}
