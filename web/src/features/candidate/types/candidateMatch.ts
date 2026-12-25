import type { CandidateWorkPolicy } from '@/features/candidate/types/workPolicy'

export interface CandidateMatch {
  id: string
  title: string
  company: string | null
  display_source_url: string
  attribution: string
  work_policy: CandidateWorkPolicy | 'unknown'
  work_policy_fit: 'preferred' | 'unspecified' | 'different' | null
  seniority: string
  seniority_source: 'provider' | 'title' | null
  seniority_fit: 'preferred' | 'unspecified' | 'different' | null
  experience_fit: 'meets_floor' | 'below_floor' | 'unspecified' | null
  employment_type: string | null
  employment_type_fit: 'preferred' | 'unspecified' | 'different' | null
  eligibility_text: string | null
  description_skill_priorities: {
    required: Record<string, string>
    preferred: Record<string, string>
  } | null
  matched_skills: string[]
  unselected_skills: string[]
  target_role_match: boolean | null
}
