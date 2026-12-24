import type { CandidateSeniority } from '@/features/candidate/types/seniority'
import { computed, ref, type Ref } from 'vue'
import type { CandidateWorkPolicy } from '@/features/candidate/types/workPolicy'
import { postJson } from '@/api/client'

interface CandidateMatch {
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
