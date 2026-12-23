import { ref } from 'vue'
import { describe, expect, it } from 'vitest'
import type { SkillRelationships } from '@/api/types/responses'
import { useSkillRelationships } from '@/features/market/utils/useSkillRelationships'

describe('skill relationship charts', () => {
  it('should limit the heatmap to ten roles and derive graph endpoints and coverage from the snapshot', () => {
    const role = { value: 'engineer', label: 'Engineer', jobs: 5, covered_jobs: 3, skills: { Python: 2 } }
    const data = ref<SkillRelationships>({
      sample: 5, matched_jobs: 3, covered_jobs: 3, skill_catalog: ['Python', 'SQL'],
      skills: [{ label: 'Python', jobs: 2 }, { label: 'SQL', jobs: 1 }],
      pairs: [{ first: 'Python', second: 'SQL', jobs: 1 }],
      roles: [...Array.from({ length: 10 }, () => role), { ...role, value: 'family:frontend-engineer', label: 'Frontend Engineer', skills: { SQL: 1 } }],
    })
    const charts = useSkillRelationships(() => data.value)
    expect(charts.heatmapRoles.value).toHaveLength(10)
    expect(charts.heatmapSkills.value.map(({ label }) => label)).toEqual(['Python'])
    expect(charts.lines.value[0]).toMatchObject({
      start: { label: 'Python', radius: 19 }, end: { label: 'SQL' }, jobs: 1, width: 7,
    })
    expect(charts.tiles.value.leaves()).toHaveLength(2)
    expect(charts.skillShare(role, 'Python')).toBe(2 / 3)
    expect(charts.skillCoverage(role, 'Python')).toBe(
      '2 of 3 with descriptions mention Python. 1 without a match. 2 excluded for missing descriptions.',
    )
    const frontend = 'family:frontend-engineer'
    void charts.selectHeatmapRole('engineer')
    void charts.selectHeatmapRole(frontend)
    void charts.selectHeatmapRole(frontend)
    expect(charts.heatmapRoles.value).toHaveLength(11)
    expect(charts.heatmapRoles.value.at(-1)?.label).toBe('Frontend Engineer')
    expect(charts.heatmapSkills.value.map(({ label }) => label)).toEqual(['Python', 'SQL'])
    charts.removeHeatmapRole(frontend)
    expect(charts.heatmapRoles.value).toHaveLength(10)
    data.value = { ...data.value, roles: [], pairs: [], skills: [] }
    expect(charts.heatmapSkills.value).toEqual([])
    expect(charts.lines.value).toEqual([])
    expect(charts.tiles.value.children).toBeUndefined()
  })
})
