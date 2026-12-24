import { describe, expect, it, vi } from 'vitest'
import { useCandidateProfile } from '@/features/candidate/utils/useCandidateProfile'

describe('useCandidateProfile', () => {
  it('should preserve zero years and send null when the number input is cleared', () => {
    const profile = useCandidateProfile()
    profile.experienceYears.value = 5
    expect(profile.experienceInput.value).toBe(5)
    profile.experienceInput.value = 0
    expect(profile.experienceYears.value).toBe(0)
    profile.experienceInput.value = ''
    expect(profile.experienceYears.value).toBeNull()
  })

  it('should group evidence without approving skills automatically', async () => {
    const skills = [
      { skill: 'Python', line: 2, excerpt: 'Skills: Python' },
      { skill: 'Python', line: 4, excerpt: 'Skills: Python, SQL' },
    ]
    const profile = useCandidateProfile(async () => ({ source: 'sample', skills }))

    await profile.load()

    expect(profile.evidenceBySkill.value.get('Python')).toEqual(skills)
    expect(profile.selectedSkills.value).toEqual([])
  })

  it('should allow a retry after the sample request fails', async () => {
    const fetchDraft = vi.fn()
      .mockRejectedValueOnce(new Error('Unavailable'))
      .mockResolvedValueOnce({ source: 'sample', skills: [] })
    const profile = useCandidateProfile(fetchDraft)

    await profile.load()
    expect(profile.failed.value).toBe(true)
    await profile.load()
    expect(profile.failed.value).toBe(false)
    expect(profile.draft.value?.source).toBe('sample')
  })

  it('should add reviewed skills from the supported candidate vocabulary', async () => {
    const profile = useCandidateProfile(
      async () => ({ source: 'sample', skills: [] }),
      async () => ['Python', 'SQL'],
    )

    await profile.loadSkillCatalog()
    profile.skillSearch.value = 'sq'
    expect(profile.skillOptions.value).toEqual(['SQL'])
    profile.selectSkill('SQL')
    profile.selectSkill('SQL')
    expect(profile.selectedSkills.value).toEqual(['SQL'])
    profile.removeSkill('SQL')
    expect(profile.selectedSkills.value).toEqual([])

    profile.skillSearch.value = 'Unrecognized'
    expect(profile.skillOptions.value).toEqual([])
  })
})
