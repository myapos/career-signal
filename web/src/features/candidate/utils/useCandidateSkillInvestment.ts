import { computed, ref, watch, type Ref } from 'vue'
import { postJson } from '@/api/client'
import type { CandidateSeniority } from '@/features/candidate/types/seniority'
import type { CandidateWorkPolicy } from '@/features/candidate/types/workPolicy'
import type {
  CandidateCareerRole,
  CandidateSkillInvestment,
} from '@/features/candidate/types/careerGuidance'

interface InvestmentPayload {
  skills: string[]
  proposed_skills: string[]
  roles: string[]
  work_policy: CandidateWorkPolicy | null
  target_seniority: CandidateSeniority | null
  eligibility: string | null
  experience_years: number | null
  employment_type: string | null
}

type RequestInvestment = (
  payload: InvestmentPayload,
) => Promise<CandidateSkillInvestment>

function requestInvestment(payload: InvestmentPayload) {
  return postJson<CandidateSkillInvestment>(
    '/candidate/fictional/skill-investment',
    payload,
  )
}

export function useCandidateSkillInvestment(
  selectedSkills: Ref<string[]>,
  selectedRoles: Ref<CandidateCareerRole[]>,
  workPreference: Ref<CandidateWorkPolicy | ''>,
  seniority: Ref<CandidateSeniority | ''>,
  location: Ref<string>,
  experienceYears: Ref<number | null>,
  employmentType: Ref<string>,
  request: RequestInvestment = requestInvestment,
) {
  const selectedInvestmentSkills = ref<string[]>([])
  const loadingInvestment = ref(false)
  const investmentState = ref<{
    key: string
    result?: CandidateSkillInvestment
  }>()
  let latestRequest = 0
  const payload = computed(() => ({
    skills: [...selectedSkills.value].sort(),
    roles: selectedRoles.value.map((role) => role.value).sort(),
    work_policy: workPreference.value || null,
    target_seniority: seniority.value || null,
    eligibility: location.value.trim() || null,
    experience_years: experienceYears.value,
    employment_type: employmentType.value || null,
  }))
  const selectionKey = computed(() => JSON.stringify(payload.value))
  const investmentResult = computed(() =>
    investmentState.value?.key === selectionKey.value
      ? investmentState.value.result
      : undefined,
  )
  const investmentFailed = computed(() =>
    investmentState.value?.key === selectionKey.value
      && !investmentState.value.result
      && !loadingInvestment.value,
  )

  watch(selectionKey, () => {
    latestRequest += 1
    selectedInvestmentSkills.value = []
    investmentState.value = undefined
    loadingInvestment.value = false
  }, { flush: 'sync' })

  async function compareInvestment() {
    const requestId = ++latestRequest
    if (
      !selectedInvestmentSkills.value.length
      || !selectedSkills.value.length
      || !selectedRoles.value.length
    ) {
      investmentState.value = undefined
      loadingInvestment.value = false
      return
    }
    const key = selectionKey.value
    loadingInvestment.value = true
    investmentState.value = { key }
    try {
      const result = await request({
        ...payload.value,
        proposed_skills: [...selectedInvestmentSkills.value],
      })
      if (requestId === latestRequest && key === selectionKey.value) {
        investmentState.value = { key, result }
      }
    } catch {
      if (requestId === latestRequest && key === selectionKey.value) {
        investmentState.value = { key }
      }
    } finally {
      if (requestId === latestRequest) loadingInvestment.value = false
    }
  }

  function toggleInvestmentSkill(skill: string) {
    selectedInvestmentSkills.value = selectedInvestmentSkills.value.includes(skill)
      ? selectedInvestmentSkills.value.filter((item) => item !== skill)
      : [...selectedInvestmentSkills.value, skill]
    void compareInvestment()
  }

  return {
    selectedInvestmentSkills,
    loadingInvestment,
    investmentResult,
    investmentFailed,
    toggleInvestmentSkill,
    compareInvestment,
  }
}
