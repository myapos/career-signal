import type { SalaryGroup, SalarySummary } from '@/api/types/responses'

export function countPublishedPay(salary?: SalarySummary) {
  return salary?.groups.reduce((total, group) => total + group.jobs, 0) ?? 0
}

const date = new Intl.DateTimeFormat(undefined, { dateStyle: 'medium' })

export function observationWindow(group: SalaryGroup, formatter = date) {
  const oldest = formatter.format(new Date(group.oldest_observation))
  const latest = formatter.format(new Date(group.latest_observation))
  return oldest === latest ? oldest : `${oldest} – ${latest}`
}

export function salaryJobsUrl(group: SalaryGroup) {
  return '/?' + new URLSearchParams({ salary_currency: group.currency, salary_period: group.period })
}
