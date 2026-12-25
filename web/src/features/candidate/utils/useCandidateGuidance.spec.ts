import { nextTick, ref } from 'vue'
import { describe, expect, it, vi } from 'vitest'
import type {
  CandidateCareerPath,
  CandidateCareerRole,
} from '@/features/candidate/types/careerGuidance'
import { useCandidateGuidance } from '@/features/candidate/utils/useCandidateGuidance'

const roleOptions: CandidateCareerRole[] = [
  {
    value: 'family:data-engineer',
    label: 'Data Engineer',
    jobs: 10,
    covered_jobs: 8,
    degraded_jobs: 0,
    oldest_observation: '2026-01-01T00:00:00Z',
    latest_observation: '2026-12-01T00:00:00Z',
  },
  {
    value: 'family:platform-engineer',
    label: 'Platform Engineer',
    jobs: 7,
    covered_jobs: 6,
    degraded_jobs: 0,
    oldest_observation: '2026-02-01T00:00:00Z',
    latest_observation: '2026-12-02T00:00:00Z',
  },
]

const guidance: CandidateCareerPath = {
  ...roleOptions[0],
  skills: [
    {
      label: 'Python',
      jobs: 6,
      required_jobs: 4,
      preferred_jobs: 1,
      selected: true,
      examples: [],
    },
    {
      label: 'SQL',
      jobs: 5,
      required_jobs: 3,
      preferred_jobs: 0,
      selected: false,
      examples: [],
    },
  ],
}

describe('useCandidateGuidance', () => {
  it('should debounce role searches and keep only the latest response', async () => {
    vi.useFakeTimers()
    const resolveSearches: Array<(roles: CandidateCareerRole[]) => void> = []
    const searchRoles = vi.fn(() => new Promise<CandidateCareerRole[]>((resolve) => {
      resolveSearches.push(resolve)
    }))
    const career = useCandidateGuidance(ref(['Python']), searchRoles)

    career.roleSearch.value = 'Data'
    await vi.advanceTimersByTimeAsync(499)
    expect(searchRoles).not.toHaveBeenCalled()
    await vi.advanceTimersByTimeAsync(1)
    await nextTick()
    expect(searchRoles).toHaveBeenCalledWith('Data')

    career.roleSearch.value = 'Platform'
    await vi.advanceTimersByTimeAsync(500)
    await nextTick()
    expect(searchRoles).toHaveBeenCalledWith('Platform')
    resolveSearches[1]([roleOptions[1]])
    await nextTick()
    resolveSearches[0]([roleOptions[0]])
    await nextTick()

    expect(career.roleOptions.value).toEqual([roleOptions[1]])
    vi.useRealTimers()
  })

  it('should limit selected career paths to three and allow removal', () => {
    const career = useCandidateGuidance(ref(['Python']))
    career.addRole(roleOptions[0])
    career.addRole(roleOptions[1])
    career.addRole({ ...roleOptions[0], value: 'third', label: 'Third Role' })
    career.addRole({ ...roleOptions[0], value: 'fourth', label: 'Fourth Role' })

    expect(career.selectedRoles.value.map((role) => role.value)).toEqual([
      'family:data-engineer',
      'family:platform-engineer',
      'third',
    ])
    career.removeRole('family:platform-engineer')
    career.addRole({ ...roleOptions[0], value: 'fourth', label: 'Fourth Role' })
    expect(career.selectedRoles.value.map((role) => role.value)).toEqual([
      'family:data-engineer',
      'third',
      'fourth',
    ])
  })

  it('should show role skill gaps with attributed evidence', async () => {
    const request = vi.fn().mockResolvedValue({ roles: [guidance] })
    const career = useCandidateGuidance(
      ref(['Python']), undefined, request,
    )
    career.addRole(roleOptions[0])

    await career.comparePaths()

    expect(request).toHaveBeenCalledWith(
      ['Python'],
      ['family:data-engineer'],
    )
    expect(career.comparisons.value?.[0].selectedSkillCount).toBe(1)
    expect(career.comparisons.value?.[0].gaps.map((skill) => skill.label))
      .toEqual(['SQL'])
  })

  it('should hide stale guidance when the profile changes during a request', async () => {
    const selectedSkills = ref(['Python'])
    const request = vi.fn().mockImplementation(async () => {
      selectedSkills.value = ['SQL']
      return { roles: [guidance] }
    })
    const career = useCandidateGuidance(selectedSkills, undefined, request)
    career.addRole(roleOptions[0])

    await career.comparePaths()

    expect(career.comparisons.value).toBeUndefined()
    expect(career.guidanceFailed.value).toBe(false)
  })

  it('should allow a retry after career guidance fails', async () => {
    const request = vi.fn()
      .mockRejectedValueOnce(new Error('Unavailable'))
      .mockResolvedValueOnce({ roles: [guidance] })
    const career = useCandidateGuidance(ref(['Python']), undefined, request)
    career.addRole(roleOptions[0])

    await career.comparePaths()
    expect(career.guidanceFailed.value).toBe(true)
    await career.comparePaths()
    expect(career.guidanceFailed.value).toBe(false)
    expect(career.comparisons.value?.[0].label).toBe('Data Engineer')
  })
})
