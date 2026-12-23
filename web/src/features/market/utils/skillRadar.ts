import type { SkillRelationships } from '@/api/types/responses'
import { skillPoint } from '@/features/market/utils/skillRelationships'

type Role = SkillRelationships['roles'][number]
interface SkillComparison {
  label: string
  jobs: number
  demand: number
  hasSkill: boolean
}

export function resolveRadarRole(roles: readonly Role[], selectedRole: string) {
  return roles.find(({ value }) => value === selectedRole) ?? roles[0]
}

export function filterRadarRoles(roles: readonly Role[], search: string) {
  const normalize = (text: string) => text.toLowerCase().replace(/[\s-]+/g, '')
  const query = normalize(search)
  return roles.filter(({ label }) => normalize(label).includes(query))
}

export function compareRoleSkills(
  role: Role | undefined,
  candidateSkills: readonly string[],
): SkillComparison[] {
  if (!role) return []
  const selected = new Set(candidateSkills)
  return Object.entries(role.skills).map(([label, jobs]) => ({
    label,
    jobs,
    demand: jobs / role.covered_jobs,
    hasSkill: selected.has(label),
  })).sort((a, b) => b.jobs - a.jobs || a.label.localeCompare(b.label))
}

export function filterCandidateSkills(catalog: readonly string[], search: string) {
  const query = search.trim().toLowerCase()
  return catalog.filter((label) => label.toLowerCase().includes(query))
}

export function buildSkillRadar(comparison: readonly SkillComparison[]) {
  const ranked = comparison.slice(0, 8)
  const axes = ranked.map(({ label, demand, hasSkill }, index) => {
    const point = (fraction: number) => skillPoint(index, ranked.length, fraction * 100)
    return {
      label,
      end: point(1),
      demandPoint: point(demand),
      candidatePoint: point(Number(hasSkill)),
      caption: point(1.23),
    }
  })
  return {
    axes,
    demandShape: axes.map(({ demandPoint: { x, y } }) => `${x},${y}`).join(' '),
    candidateShape: axes.map(({ candidatePoint: { x, y } }) => `${x},${y}`).join(' '),
  }
}
