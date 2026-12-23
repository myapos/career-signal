import type { BreakdownField } from '@/features/market/types/marketBreakdownQuery'
import type { MarketBucket } from '@/api/types/responses'

export function breakdownJobsUrl(bucket: MarketBucket) {
  if (bucket.dimension === 'role') {
    return '/?' + new URLSearchParams({ role_family: bucket.value })
  }
  return '/?' + new URLSearchParams({ [bucket.dimension]: bucket.label ?? bucket.value })
}

export const dimensions = [
  { field: 'work_policy', label: 'Work policy', filter: 'Work policy' },
  { field: 'seniority', label: 'Seniority', filter: 'Seniority' },
  { field: 'company', label: 'Top 10 companies', filter: 'Company' },
  { field: 'role', label: 'Top 10 role groups', filter: 'Role group' },
  { field: 'skill', label: 'Top 10 skills', filter: 'Skill' },
] as const
export const options = [...dimensions, { field: 'salary', label: 'Published pay' }] as const

export function readBreakdownSelection(search: string): BreakdownField[] {
  const values = new URLSearchParams(search).getAll('breakdown')
  const fields = options.filter(({ field }) => values.includes(field)).map(({ field }) => field)
  return fields.length || values.includes('') ? fields : [dimensions[0].field]
}

export function withBreakdownSelection(href: string, fields: readonly BreakdownField[]): URL {
  const url = new URL(href)
  url.searchParams.delete('breakdown')
  for (const field of fields.length ? fields : ['']) {
    url.searchParams.append('breakdown', field)
  }
  return url
}
