import type { CandidateSeniority } from '@/features/candidate/types/seniority'
import { computed, ref } from 'vue'
import type { CandidateWorkPolicy } from '@/features/candidate/types/workPolicy'
import { get } from '@/api/client'

interface SkillEvidence {
  skill: string
  line: number
  excerpt: string
}

interface CandidateDraft {
  source: string
  skills: SkillEvidence[]
}

function fetchSkillCatalog() {
  return get<string[]>('/candidate/profile/skills')
}

export function useCandidateProfile(
  fetchDraft = () => get<CandidateDraft>('/candidate/fictional'),
  fetchCatalog = fetchSkillCatalog,
) {
  const draft = ref<CandidateDraft>()
  const loading = ref(false)
  const failed = ref(false)
  const skillCatalog = ref<string[]>([])
  const skillCatalogLoading = ref(false)
  const skillCatalogFailed = ref(false)
  const skillSearch = ref('')
  const selectedSkills = ref<string[]>([])
  const experience = ref('')
  const experienceYears = ref<number | null>(null)
  const experienceInput = computed({
    get: () => experienceYears.value,
    set: (value: number | string | null) => {
      experienceYears.value = typeof value === 'number' ? value : null
    },
  })
  const seniority = ref<CandidateSeniority | ''>('')
  const domain = ref('')
  const goals = ref('')
  const location = ref('')
  const workPreferences = ref<CandidateWorkPolicy | ''>('')
  const employmentPreference = ref<
    '' | 'full_time' | 'part_time' | 'contract' | 'freelance' | 'internship' | 'temporary'
  >('')

  const evidenceBySkill = computed(() => {
    const groups = new Map<string, SkillEvidence[]>()
    for (const item of draft.value?.skills ?? []) {
      const group = groups.get(item.skill) ?? []
      group.push(item)
      groups.set(item.skill, group)
    }
    return groups
  })

  async function load() {
    if (loading.value || draft.value) return
    loading.value = true
    failed.value = false
    try {
      draft.value = await fetchDraft()
    } catch {
      failed.value = true
    } finally {
      loading.value = false
    }
  }

  async function loadSkillCatalog() {
    if (skillCatalogLoading.value || skillCatalog.value.length) return
    skillCatalogLoading.value = true
    skillCatalogFailed.value = false
    try {
      skillCatalog.value = await fetchCatalog()
    } catch {
      skillCatalogFailed.value = true
    } finally {
      skillCatalogLoading.value = false
    }
  }

  const skillOptions = computed(() => {
    const query = skillSearch.value.trim().toLowerCase()
    return skillCatalog.value.filter((skill) => skill.toLowerCase().includes(query))
  })

  function selectSkill(match: string) {
    if (!selectedSkills.value.includes(match)) {
      selectedSkills.value = [...selectedSkills.value, match]
    }
    skillSearch.value = ''
  }

  function removeSkill(skill: string) {
    selectedSkills.value = selectedSkills.value.filter((item) => item !== skill)
  }

  return {
    draft, loading, failed, load, skillCatalog, skillCatalogLoading,
    skillCatalogFailed, skillSearch, skillOptions, loadSkillCatalog,
    selectSkill, removeSkill, selectedSkills, evidenceBySkill,
    experience, experienceYears, experienceInput, seniority, domain, goals, location,
    workPreferences, employmentPreference,
  }
}
