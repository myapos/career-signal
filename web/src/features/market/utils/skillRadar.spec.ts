import { describe, expect, it } from 'vitest'
import {
  buildSkillRadar,
  compareRoleSkills,
  filterCandidateSkills,
  resolveRadarRole,
} from '@/features/market/utils/skillRadar'

describe('skill radar calculations', () => {
  const role = {
    value: 'data-engineer',
    label: 'Data Engineer',
    jobs: 6,
    covered_jobs: 4,
    skills: { SQL: 4, Python: 2, AWS: 2 },
  }
  const otherRole = { ...role, value: 'platform-engineer', skills: { Kubernetes: 3 } }

  it('should resolve the selected role and fall back to the first available role', () => {
    expect(resolveRadarRole([role, otherRole], otherRole.value)).toBe(otherRole)
    expect(resolveRadarRole([role, otherRole], 'missing')).toBe(role)
    expect(resolveRadarRole([], '')).toBeUndefined()
  })

  it('should rank role skills by mentions and compare against selected skills', () => {
    expect(compareRoleSkills(role, ['SQL', 'Terraform'])).toEqual([
      { label: 'SQL', jobs: 4, demand: 1, hasSkill: true },
      { label: 'AWS', jobs: 2, demand: 0.5, hasSkill: false },
      { label: 'Python', jobs: 2, demand: 0.5, hasSkill: false },
    ])
    expect(compareRoleSkills(undefined, ['SQL'])).toEqual([])
  })

  it('should search the catalog by a trimmed case-insensitive substring', () => {
    const catalog = ['PostgreSQL', 'Python', 'SQLAlchemy']
    expect(filterCandidateSkills(catalog, ' sQl ')).toEqual(['PostgreSQL', 'SQLAlchemy'])
    expect(filterCandidateSkills(catalog, ' ')).toEqual(catalog)
    expect(filterCandidateSkills(catalog, 'missing')).toEqual([])
  })

  it('should plot up to eight axes with independent role demand and candidate markers', () => {
    const comparison = Array.from({ length: 10 }, (_, index) => ({
      label: `Skill ${index}`, jobs: 2, demand: 0.5, hasSkill: index === 0,
    }))
    const { axes, demandShape, candidateShape } = buildSkillRadar(comparison)
    expect(axes).toHaveLength(8)
    expect(axes[0].demandPoint).toEqual({ x: 240, y: 95 })
    expect(axes[0].candidatePoint).toEqual({ x: 240, y: 45 })
    expect(axes[1].candidatePoint).toEqual({ x: 240, y: 145 })
    expect(demandShape.split(' ')).toHaveLength(8)
    expect(candidateShape.split(' ')).toHaveLength(8)
    expect(buildSkillRadar([])).toEqual({ axes: [], demandShape: '', candidateShape: '' })
  })
})
