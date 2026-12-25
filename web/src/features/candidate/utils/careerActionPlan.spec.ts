import { describe, expect, it } from 'vitest'
import { careerActionPlan } from '@/features/candidate/utils/careerActionPlan'
import type { CandidateCareerPath, CandidateCareerSkill } from '@/features/candidate/types/careerGuidance'

describe('careerActionPlan', () => {
  it('should prioritize unselected skills by explicit requirements then frequency', () => {
    const skill = (label: string, jobs: number, required_jobs: number, selected = false): CandidateCareerSkill => ({
      label, jobs, required_jobs, selected, preferred_jobs: 0, examples: [],
    })
    const path: CandidateCareerPath = {
      value: 'data', label: 'Data Engineer', jobs: 10, covered_jobs: 8,
      degraded_jobs: 0,
      oldest_observation: '', latest_observation: '',
      skills: [skill('Python', 5, 1, true), skill('SQL', 7, 0), skill('Docker', 2, 1), skill('AWS', 3, 1), skill('None', 0, 0)],
    }
    const plan = careerActionPlan(path)
    expect(plan.strengths.map((entry) => entry.label)).toEqual(['Python'])
    expect(plan.priorities.map((entry) => entry.label)).toEqual(['AWS', 'Docker', 'SQL'])
    expect(path.skills[0]?.label).toBe('Python')
  })

  it('should return no suggestions when listing evidence is unavailable', () => {
    const plan = careerActionPlan({
      value: 'empty', label: 'Role', jobs: 0, covered_jobs: 0,
      degraded_jobs: 0,
      oldest_observation: '', latest_observation: '', skills: [],
    })
    expect(plan).toEqual({ strengths: [], priorities: [] })
  })
})
