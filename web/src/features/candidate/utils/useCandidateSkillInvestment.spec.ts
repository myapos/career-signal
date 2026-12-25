import { ref } from 'vue'
import { describe, expect, it, vi } from 'vitest'
import type { CandidateSkillInvestment } from '@/features/candidate/types/careerGuidance'
import { useCandidateSkillInvestment } from '@/features/candidate/utils/useCandidateSkillInvestment'

const result: CandidateSkillInvestment = {
  proposed_skill: null,
  proposed_skills: ['PyTorch', 'SQL'],
  roles: ['family:ai-ml-engineer', 'family:data-engineer'],
  basis: 'current_listings',
  baseline_matches: 1,
  after_matches: 3,
  newly_matching: 2,
  examples: [],
}

function setup(request = vi.fn().mockResolvedValue(result)) {
  const selectedSkills = ref(['FastAPI'])
  const selectedRoles = ref([
    {
      value: 'family:ai-ml-engineer',
      label: 'AI/ML Engineer',
      jobs: 5,
      covered_jobs: 4,
      degraded_jobs: 0,
      oldest_observation: '2026-01-01T00:00:00Z',
      latest_observation: '2026-12-01T00:00:00Z',
    },
    {
      value: 'family:data-engineer',
      label: 'Data Engineer',
      jobs: 4,
      covered_jobs: 4,
      degraded_jobs: 0,
      oldest_observation: '2026-01-01T00:00:00Z',
      latest_observation: '2026-12-01T00:00:00Z',
    },
  ])
  const location = ref(' Greece ')
  const investment = useCandidateSkillInvestment(
    selectedSkills, selectedRoles, ref<'remote' | ''>('remote'),
    ref<'junior' | ''>('junior'), location, ref<number | null>(2),
    ref('full_time'), request,
  )
  return { selectedSkills, selectedRoles, location, request, investment }
}

describe('useCandidateSkillInvestment', () => {
  it('should combine and remove proposed skills with the reviewed profile and filters', async () => {
    const { request, investment } = setup()

    investment.toggleInvestmentSkill('PyTorch')
    investment.toggleInvestmentSkill('SQL')
    await vi.waitFor(() => expect(investment.investmentResult.value).toEqual(result))
    expect(request).toHaveBeenLastCalledWith({
      skills: ['FastAPI'],
      proposed_skills: ['PyTorch', 'SQL'],
      roles: ['family:ai-ml-engineer', 'family:data-engineer'],
      work_policy: 'remote',
      target_seniority: 'junior',
      eligibility: 'Greece',
      experience_years: 2,
      employment_type: 'full_time',
    })
    investment.toggleInvestmentSkill('PyTorch')
    expect(investment.selectedInvestmentSkills.value).toEqual(['SQL'])
    expect(request).toHaveBeenLastCalledWith(expect.objectContaining({
      proposed_skills: ['SQL'],
    }))
    investment.toggleInvestmentSkill('SQL')
    expect(investment.selectedInvestmentSkills.value).toEqual([])
    expect(investment.investmentResult.value).toBeUndefined()
    expect(investment.loadingInvestment.value).toBe(false)
    expect(request).toHaveBeenCalledTimes(3)
  })

  it('should ignore out-of-order results when the proposed skills change', async () => {
    const resolvers: Array<(value: CandidateSkillInvestment) => void> = []
    const { investment } = setup(vi.fn(() => new Promise<CandidateSkillInvestment>(
      (resolve) => resolvers.push(resolve),
    )))
    investment.toggleInvestmentSkill('PyTorch')
    investment.toggleInvestmentSkill('SQL')
    expect(investment.loadingInvestment.value).toBe(true)
    expect(investment.investmentFailed.value).toBe(false)
    resolvers[1]!(result)
    await vi.waitFor(() => expect(investment.investmentResult.value).toEqual(result))
    resolvers[0]!({ ...result, proposed_skills: ['PyTorch'], newly_matching: 1 })
    await Promise.resolve()
    expect(investment.investmentResult.value).toEqual(result)
    expect(investment.loadingInvestment.value).toBe(false)
  })

  it('should clear the scenario when profile or role filters change', async () => {
    const { investment, selectedSkills, location } = setup()
    investment.toggleInvestmentSkill('PyTorch')
    await vi.waitFor(() => expect(investment.investmentResult.value).toEqual(result))
    selectedSkills.value = ['Python']
    expect(investment.selectedInvestmentSkills.value).toEqual([])
    expect(investment.investmentResult.value).toBeUndefined()
    investment.toggleInvestmentSkill('SQL')
    location.value = 'Germany'
    expect(investment.selectedInvestmentSkills.value).toEqual([])
    await Promise.resolve()
    expect(investment.investmentResult.value).toBeUndefined()
  })

  it('should surface failures and retry all selected skills', async () => {
    const { investment, request } = setup(
      vi.fn().mockRejectedValueOnce(new Error('Unavailable')).mockResolvedValueOnce(result),
    )
    investment.toggleInvestmentSkill('PyTorch')
    await vi.waitFor(() => expect(investment.investmentFailed.value).toBe(true))
    await investment.compareInvestment()
    expect(request).toHaveBeenLastCalledWith(expect.objectContaining({
      proposed_skills: ['PyTorch'],
    }))
    expect(investment.investmentFailed.value).toBe(false)
    expect(investment.investmentResult.value).toEqual(result)
  })
})
