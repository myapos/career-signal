import { computed, ref } from 'vue'
import { useDebouncedSearch } from '@/shared/utils/useDebouncedSearch'
import type { SkillRelationships } from '@/api/types/responses'
import {
  buildSkillRadar,
  compareRoleSkills,
  filterCandidateSkills,
  resolveRadarRole,
} from '@/features/market/utils/skillRadar'

export function useSkillRadar(data: () => Pick<SkillRelationships, 'roles' | 'skill_catalog'>) {
  const selectedRole = ref('')
  const candidateSkills = ref<string[]>([])
  const skillSearch = ref('')
  const { appliedQuery } = useDebouncedSearch(skillSearch)
  const role = computed(() => resolveRadarRole(data().roles, selectedRole.value))
  const comparison = computed(() => compareRoleSkills(role.value, candidateSkills.value))
  const selectedRoleSkillCount = computed(() => comparison.value.filter(({ hasSkill }) => hasSkill).length)
  const checklist = computed(() => filterCandidateSkills(data().skill_catalog, appliedQuery.value ?? ''))
  const radar = computed(() => buildSkillRadar(comparison.value))

  return { selectedRole, candidateSkills, skillSearch, role, comparison, selectedRoleSkillCount, checklist, radar }
}
