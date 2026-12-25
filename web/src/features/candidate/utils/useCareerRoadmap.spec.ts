import { ref } from 'vue'
import { describe, expect, it } from 'vitest'
import type { CandidateCareerPath } from '@/features/candidate/types/careerGuidance'
import { useCareerRoadmap } from '@/features/candidate/utils/useCareerRoadmap'

describe('useCareerRoadmap', () => {
  it('should let the candidate select, reorder, and remove evidenced skills', () => {
    const skill = (label: string) => ({ label, jobs: 1, required_jobs: 0, preferred_jobs: 0, selected: false, examples: [] })
    const path = ref<CandidateCareerPath>({ value: 'data', label: 'Data', jobs: 1, covered_jobs: 1, degraded_jobs: 0, oldest_observation: '', latest_observation: '', skills: [skill('SQL'), skill('Python')] })
    const roadmap = useCareerRoadmap(path)
    roadmap.toggleSkill('SQL')
    roadmap.toggleSkill('Python')
    roadmap.toggleSkill('Unknown')
    roadmap.moveSkill('Python', -1)
    expect(roadmap.selectedSkills.value).toEqual(['Python', 'SQL'])
    roadmap.moveSkill('Python', -1)
    roadmap.toggleSkill('SQL')
    expect(roadmap.selectedSkills.value).toEqual(['Python'])
    path.value = { ...path.value, skills: [skill('SQL')] }
    expect(roadmap.selectedSkills.value).toEqual([])
  })
})
