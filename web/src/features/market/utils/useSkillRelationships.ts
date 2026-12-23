import { computed, nextTick, ref, type Ref } from 'vue'
import type { SkillRelationships } from '@/api/types/responses'
import { skillPoint, skillTreemap } from '@/features/market/utils/skillRelationships'

export function useSkillRelationships(
  data: () => SkillRelationships,
  heatmapTable?: Readonly<Ref<HTMLTableElement | null>>,
) {
  function skillCoverage(
    role: SkillRelationships['roles'][number],
    skill: string,
  ) {
    const matched = role.skills[skill] ?? 0
    const uncovered = role.jobs - role.covered_jobs
    return `${matched} of ${role.covered_jobs} with descriptions mention ${skill}. ${role.covered_jobs - matched} without a match. ${uncovered} excluded for missing descriptions.`
  }

  function skillShare(role: SkillRelationships['roles'][number], skill: string) {
    return (role.skills[skill] ?? 0) / role.covered_jobs
  }

  const pickedRoleIds = ref<string[]>([])
  const hiddenRoleIds = ref<string[]>([])
  const selectedHeatmapRole = ref('')
  const rolesById = computed(() => new Map(data().roles.map((role) => [role.value, role])))
  const pickedRoles = computed(() => pickedRoleIds.value.flatMap((id) => {
    const role = rolesById.value.get(id)
    return role ? [role] : []
  }))
  const heatmapRoles = computed(() => {
    const visible = new Set([
      ...data().roles.slice(0, 10).map(({ value }) => value),
      ...pickedRoleIds.value,
    ])
    return data().roles.filter(({ value }) => visible.has(value) && !hiddenRoleIds.value.includes(value))
      .sort((first, second) => first.label.localeCompare(second.label))
  })

  async function selectHeatmapRole(value: string) {
    if (!rolesById.value.has(value)) return
    if (!pickedRoleIds.value.includes(value)) pickedRoleIds.value.push(value)
    hiddenRoleIds.value = hiddenRoleIds.value.filter((id) => id !== value)
    selectedHeatmapRole.value = value
    await nextTick()
    const index = heatmapRoles.value.findIndex((role) => role.value === value)
    const row = heatmapTable?.value?.tBodies[0]?.rows[index]
    row?.focus({ preventScroll: true })
    row?.scrollIntoView?.({ block: 'center', inline: 'nearest' })
  }

  function removeHeatmapRole(value: string) {
    pickedRoleIds.value = pickedRoleIds.value.filter((id) => id !== value)
    if (!hiddenRoleIds.value.includes(value)) hiddenRoleIds.value.push(value)
    if (selectedHeatmapRole.value === value) selectedHeatmapRole.value = ''
  }

  const heatmapSkills = computed(() => data().skills.filter(({ label }) =>
    heatmapRoles.value.some(({ skills }) => skills[label] > 0),
  ))
  const tiles = computed(() => skillTreemap(data().skills))
  const edges = computed(() => data().pairs.slice(0, 20))
  const nodes = computed(() => {
    const names = new Set(edges.value.flatMap(({ first, second }) => [first, second]))
    return new Map(
      data().skills.filter(({ label }) => names.has(label)).map((skill, index) => [
        skill.label, {
          ...skillPoint(index, names.size, 103),
          ...skill,
          radius: 19 * Math.sqrt(skill.jobs / data().skills[0].jobs),
        },
      ]),
    )
  })
  const lines = computed(() => edges.value.map((edge) => ({
    ...edge,
    width: 1 + 6 * edge.jobs / edges.value[0].jobs,
    start: nodes.value.get(edge.first)!,
    end: nodes.value.get(edge.second)!,
  })))

  return {
    skillCoverage, skillShare, heatmapRoles, heatmapSkills, pickedRoles, selectedHeatmapRole,
    selectHeatmapRole, removeHeatmapRole, tiles, edges, nodes, lines,
  }
}
