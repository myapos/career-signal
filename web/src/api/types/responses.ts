interface JobIdentity {
  id: string
  title: string
  company: string | null
}

export interface Job extends JobIdentity {
  stale: boolean
  location_text: string | null
  eligibility_text: string | null
  work_policy: string
  salary_min: string | null
  salary_max: string | null
  salary_currency: string | null
  salary_period: string | null
}

export interface JobPage {
  jobs: Job[]
  next_offset: number | null
  total: number
}

export interface Provider {
  provider: string
  attribution: string
  provider_url: string
  status: string
  current_observations: number
  last_success_at: string | null
  retry_at: string | null
  reason: string | null
}

export interface MarketBucket {
  dimension: 'work_policy' | 'seniority' | 'company' | 'role' | 'skill'
  value: string
  label: string | null
  jobs: number
  oldest_observation: string
  latest_observation: string
}

export interface SalaryGroup {
  currency: string
  period: string
  jobs: number
  sources: Record<string, number>
  oldest_observation: string
  latest_observation: string
  lowest_minimum: string | null
  highest_minimum: string | null
  median_minimum: string | null
}

export interface SalarySummary {
  minimum_sample: number
  groups: SalaryGroup[]
}

export interface Summary {
  eligibility_options: string[]
  breakdowns: MarketBucket[]
  salary?: SalarySummary
  skill_relationships?: SkillRelationships
  current_totals: { canonical_jobs: number; unlinked_observations: number }
  current_source_coverage: {
    provider_id: string
    observations: number
    missing_location: number
    missing_eligibility: number
    missing_salary: number
    latest_observation: string
  }[]
}

export interface JobDetail {
  current_display: {
    eligibility_text: string | null
    display_provider_id: string
  } | null
  job: JobIdentity
  sources: {
    id: string
    provider_id: string
    external_id: string
    source_url: string
    observed_at: string
  }[]
}

export interface SkillCount {
  label: string
  jobs: number
}

export interface SkillRelationships {
  sample: number
  skill_catalog: string[]
  matched_jobs: number
  covered_jobs: number
  skills: SkillCount[]
  pairs: { first: string; second: string; jobs: number }[]
  roles: { value: string; label: string; jobs: number; covered_jobs: number; skills: Record<string, number> }[]
}
