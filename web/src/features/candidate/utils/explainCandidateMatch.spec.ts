import { describe, expect, it } from 'vitest'
import type { CandidateMatch } from '@/features/candidate/types/candidateMatch'
import { explainCandidateMatch } from '@/features/candidate/utils/explainCandidateMatch'

const match: CandidateMatch = {
  id: 'job-1',
  title: 'Python Engineer',
  company: 'Example Co',
  display_source_url: 'https://example.invalid/job',
  attribution: 'Example',
  work_policy: 'remote',
  work_policy_fit: 'preferred',
  seniority: 'senior',
  seniority_source: 'title',
  seniority_fit: 'preferred',
  experience_fit: 'meets_floor',
  employment_type: 'full_time',
  employment_type_fit: 'preferred',
  eligibility_text: 'Greece',
  description_skill_priorities: {
    required: { Python: 'minimum qualifications' },
    preferred: { SQL: 'nice to have' },
  },
  matched_skills: ['Python'],
  unselected_skills: ['SQL'],
  target_role_match: true,
}

describe('explainCandidateMatch', () => {
  it('should describe only the selected match evidence and fit signals', () => {
    expect(explainCandidateMatch(match)).toEqual([
      'This listing is in your selected target role group.',
      'Profile-selected skills mentioned: Python.',
      'Other tracked skills mentioned: SQL.',
      'The listing labels these skills as required: Python.',
      'The listing labels these skills as preferred: SQL.',
      'The listed work setup matches your preference.',
      'The target seniority matches the senior level reported by the job title.',
      'The recognized seniority meets the selected experience floor.',
      'The employment type matches your preference.',
      'Provider-listed eligible locations: Greece.',
    ])
  })

  it('should disclose unclear signals without claiming fit', () => {
    expect(
      explainCandidateMatch({
        ...match,
        target_role_match: false,
        work_policy_fit: 'unspecified',
        seniority_fit: 'unspecified',
        seniority_source: null,
        experience_fit: 'unspecified',
        employment_type: null,
        employment_type_fit: 'unspecified',
        description_skill_priorities: null,
        unselected_skills: [],
        eligibility_text: null,
      }),
    ).toEqual([
      'This listing is outside your selected target role group but matches selected skills.',
      'Profile-selected skills mentioned: Python.',
      'The listing does not specify its work setup.',
      'Seniority is unclear in the listing.',
      'Experience relevance is unclear from the listing.',
      'The listing does not specify its employment type.',
    ])
  })
})
