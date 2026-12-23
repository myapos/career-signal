import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { SkillRelationships } from '@/api/types/responses'
import { useSkillRadar } from '@/features/market/utils/useSkillRadar'

describe('candidate radar state', () => {
  beforeEach(() => vi.useFakeTimers())
  afterEach(() => vi.useRealTimers())

  it('should keep candidate selections while filtering the catalog or switching roles', () => {
    const roles: SkillRelationships['roles'] = [
      { value: 'data', label: 'Data Engineer', jobs: 2, covered_jobs: 2, skills: { Python: 2, SQL: 1 } },
      { value: 'platform', label: 'Platform Engineer', jobs: 2, covered_jobs: 2, skills: { Python: 1 } },
    ]
    const radar = useSkillRadar(() => ({ roles, skill_catalog: ['Python', 'SQL'] }))
    radar.candidateSkills.value = ['SQL']
    expect(radar.selectedRoleSkillCount.value).toBe(1)
    radar.skillSearch.value = 'python'
    vi.runOnlyPendingTimers()
    expect(radar.checklist.value).toEqual(['Python'])
    radar.selectedRole.value = 'platform'
    expect(radar.role.value?.value).toBe('platform')
    expect(radar.selectedRoleSkillCount.value).toBe(0)
    expect(radar.candidateSkills.value).toEqual(['SQL'])
  })
})
