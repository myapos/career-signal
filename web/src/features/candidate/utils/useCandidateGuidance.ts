import { computed, ref, watch, type Ref } from 'vue'
import { get, postJson } from '@/api/client'
import { useDebouncedSearch } from '@/shared/utils/useDebouncedSearch'
import type {
  CandidateCareerPath,
  CandidateCareerRole,
} from '@/features/candidate/types/careerGuidance'

function fetchRoles(query: string) {
  return get<CandidateCareerRole[]>(
    `/candidate/fictional/career-roles?q=${encodeURIComponent(query)}`,
  )
}

function compareRoles(skills: string[], roles: string[]) {
  return postJson<{ roles: CandidateCareerPath[] }>(
    '/candidate/fictional/career-guidance',
    { skills, roles },
  )
}

export function useCandidateGuidance(
  selectedSkills: Ref<string[]>,
  searchRoleOptions = fetchRoles,
  requestGuidance = compareRoles,
) {
  const availableRoles = ref<CandidateCareerRole[]>([])
  const loadingRoles = ref(false)
  const rolesFailed = ref(false)
  const selectedRoles = ref<CandidateCareerRole[]>([])
  const roleSearch = ref('')
  const roleSearchOpen = ref(false)
  const { appliedQuery } = useDebouncedSearch(roleSearch)
  const resultsQuery = ref<string | null>(null)
  let latestRoleRequest = 0
  const loadingGuidance = ref(false)
  const guidanceResult = ref<{ key: string; roles?: CandidateCareerPath[] }>()
  const selectionKey = computed(() => JSON.stringify([
    [...selectedSkills.value].sort(),
    selectedRoles.value.map((role) => role.value).sort(),
  ]))
  const roleOptions = computed(() =>
    resultsQuery.value === roleSearch.value.trim() ? availableRoles.value : [],
  )
  const roleSearchPending = computed(() =>
    roleSearch.value.trim().length >= 2
    && (appliedQuery.value ?? '').trim() !== roleSearch.value.trim(),
  )
  const roleSearchFailed = computed(() =>
    rolesFailed.value && resultsQuery.value === roleSearch.value.trim(),
  )
  const paths = computed(() =>
    guidanceResult.value?.key === selectionKey.value
      ? guidanceResult.value.roles
      : undefined,
  )
  const guidanceFailed = computed(() =>
    guidanceResult.value?.key === selectionKey.value
      && !guidanceResult.value.roles,
  )
  const comparisons = computed(() => paths.value?.map((path) => ({
    ...path,
    selectedSkillCount: path.skills.filter((skill) => skill.selected).length,
    gaps: path.skills.filter((skill) => !skill.selected),
  })))

  async function searchRoles(query = appliedQuery.value) {
    const term = query?.trim() ?? ''
    if (term.length === 1) return
    const requestId = ++latestRoleRequest
    loadingRoles.value = true
    rolesFailed.value = false
    resultsQuery.value = term
    availableRoles.value = []
    try {
      const results = await searchRoleOptions(term)
      if (requestId !== latestRoleRequest) return
      availableRoles.value = results
    } catch {
      if (requestId === latestRoleRequest) rolesFailed.value = true
    } finally {
      if (requestId === latestRoleRequest) {
        loadingRoles.value = false
      }
    }
  }

  watch(appliedQuery, (query) => {
    const term = query?.trim() ?? ''
    if (term.length === 1) {
      latestRoleRequest += 1
      availableRoles.value = []
      resultsQuery.value = term
      loadingRoles.value = false
      rolesFailed.value = false
      return
    }
    if (!term && !roleSearchOpen.value) {
      latestRoleRequest += 1
      availableRoles.value = []
      resultsQuery.value = null
      loadingRoles.value = false
      rolesFailed.value = false
      return
    }
    void searchRoles(term)
  })

  function addRole(role: CandidateCareerRole) {
    if (
      selectedRoles.value.some((item) => item.value === role.value)
      || selectedRoles.value.length >= 3
    ) return
    selectedRoles.value = [...selectedRoles.value, role]
    roleSearch.value = ''
  }

  function removeRole(value: string) {
    selectedRoles.value = selectedRoles.value.filter((role) => role.value !== value)
  }

  function openRoleSearch() {
    roleSearchOpen.value = true
    if (
      resultsQuery.value !== roleSearch.value.trim()
      && !loadingRoles.value
      && !rolesFailed.value
    ) void searchRoles(roleSearch.value)
  }

  async function comparePaths() {
    if (
      loadingGuidance.value
      || !selectedSkills.value.length
      || !selectedRoles.value.length
    ) return
    const key = selectionKey.value
    loadingGuidance.value = true
    guidanceResult.value = undefined
    try {
      const result = await requestGuidance(
        [...selectedSkills.value].sort(),
        selectedRoles.value.map((role) => role.value).sort(),
      )
      guidanceResult.value = { key, roles: result.roles }
    } catch {
      guidanceResult.value = { key }
    } finally {
      loadingGuidance.value = false
    }
  }

  return {
    availableRoles,
    loadingRoles,
    rolesFailed,
    selectedRoles,
    roleSearch,
    roleOptions,
    roleSearchPending,
    roleSearchFailed,
    loadingGuidance,
    guidanceFailed,
    comparisons,
    searchRoles,
    closeRoleSearch: () => { roleSearchOpen.value = false },
    addRole,
    removeRole,
    openRoleSearch,
    comparePaths,
  }
}
