import type { CandidateSeniority } from '@/features/candidate/types/seniority'
import { computed, ref, type Ref } from 'vue'
import type { CandidateMatch } from '@/features/candidate/types/candidateMatch'
import type { CandidateWorkPolicy } from '@/features/candidate/types/workPolicy'
import { postJson } from '@/api/client'

function fetchMatches(
  skills: string[],
  preference: CandidateWorkPolicy | '',
  targetSeniority: CandidateSeniority | '',
  eligibility: string,
  experienceYears: number | null,
  employmentType: string,
  targetRole: string,
) {
  return postJson<{ matches: CandidateMatch[] }>('/candidate/fictional/matches', {
    skills,
    work_policy: preference || null,
    target_seniority: targetSeniority || null,
    eligibility: eligibility || null,
    experience_years: experienceYears,
    employment_type: employmentType || null,
    target_role: targetRole || null,
  })
}

export function useCandidateMatches(
  selectedSkills: Ref<string[]>,
  workPreference: Ref<CandidateWorkPolicy | ''>,
  seniority: Ref<CandidateSeniority | ''>,
  location: Ref<string>,
  experienceYears: Ref<number | null>,
  employmentType: Ref<string>,
  requestMatches = fetchMatches,
  targetRole: Ref<string> = ref(''),
) {
  const loadingMatches = ref(false)
  const matchResult = ref<{ key: string; rows?: CandidateMatch[] }>()
  const eligibility = computed(() => location.value.trim())
  const selectionKey = computed(() => JSON.stringify([
    workPreference.value, seniority.value, eligibility.value, [...selectedSkills.value].sort(),
    experienceYears.value, employmentType.value, targetRole.value,
  ]))
  const matches = computed(() =>
    matchResult.value?.key === selectionKey.value ? matchResult.value.rows : undefined,
  )
  const matchesFailed = computed(() =>
    matchResult.value?.key === selectionKey.value && !matchResult.value.rows,
  )

  async function findMatches() {
    if (loadingMatches.value || !selectedSkills.value.length) return
    const key = selectionKey.value
    loadingMatches.value = true
    matchResult.value = undefined
    try {
      const result = await requestMatches(
        [...selectedSkills.value], workPreference.value, seniority.value, eligibility.value,
        experienceYears.value, employmentType.value, targetRole.value,
      )
      matchResult.value = { key, rows: result.matches }
    } catch {
      matchResult.value = { key }
    } finally {
      loadingMatches.value = false
    }
  }

  return { matches, matchesFailed, loadingMatches, findMatches }
}
