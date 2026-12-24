export interface CandidateCareerRole {
  value: string
  label: string
  jobs: number
  covered_jobs: number
  oldest_observation: string
  latest_observation: string
}

export interface CandidateCareerSkillSource {
  title: string
  source_url: string
  provider_id: string
  observed_at: string
  attribution: string
}

export interface CandidateCareerSkill {
  label: string
  jobs: number
  required_jobs: number
  preferred_jobs: number
  selected: boolean
  examples: CandidateCareerSkillSource[]
}

export interface CandidateCareerPath extends CandidateCareerRole {
  skills: CandidateCareerSkill[]
}
