import type { CandidateSeniority } from '@/features/candidate/types/seniority'
import { ref } from 'vue'
import { describe, expect, it, vi } from 'vitest'
import type { CandidateWorkPolicy } from '@/features/candidate/types/workPolicy'
import { useCandidateMatches } from '@/features/candidate/utils/useCandidateMatches'

describe('useCandidateMatches', () => {
  it('should send the selected target role and invalidate results when it changes', async () => {
    const targetRole = ref('family:data-engineer')
    const fetchMatches = vi.fn().mockResolvedValue({ matches: [] })
    const matching = useCandidateMatches(
      ref(['Python']), ref(''), ref(''), ref(''), ref(null), ref(''), fetchMatches, targetRole,
    )

    await matching.findMatches()
    expect(fetchMatches).toHaveBeenCalledWith(['Python'], '', '', '', null, '', 'family:data-engineer')
    expect(matching.matches.value).toEqual([])
    targetRole.value = ''
    expect(matching.matches.value).toBeUndefined()
  })
  it('should hide previous results when the skill selection changes', async () => {
    const selection = ref(['Python'])
    const fetchMatches = vi.fn().mockResolvedValue({ matches: [] })
    const matching = useCandidateMatches(selection, ref(''), ref(''), ref(''), ref(null), ref(''), fetchMatches)

    await matching.findMatches()
    expect(fetchMatches).toHaveBeenCalledWith(['Python'], '', '', '', null, '', '')
    expect(matching.matches.value).toEqual([])

    selection.value.push('SQL')
    expect(matching.matches.value).toBeUndefined()
  })

  it('should hide a response for skills changed during the request', async () => {
    const selection = ref(['Python'])
    const matching = useCandidateMatches(selection, ref(''), ref(''), ref(''), ref(null), ref(''), async () => {
      selection.value = ['SQL']
      return { matches: [] }
    })

    await matching.findMatches()

    expect(matching.loadingMatches.value).toBe(false)
    expect(matching.matches.value).toBeUndefined()
    expect(matching.matchesFailed.value).toBe(false)
  })

  it('should send the work preference and invalidate results when it changes', async () => {
    const preference = ref<CandidateWorkPolicy | ''>('remote')
    const fetchMatches = vi.fn().mockResolvedValue({ matches: [] })
    const matching = useCandidateMatches(ref(['Python']), preference, ref(''), ref(''), ref(null), ref(''), fetchMatches)

    await matching.findMatches()
    expect(fetchMatches).toHaveBeenCalledWith(['Python'], 'remote', '', '', null, '', '')
    expect(matching.matches.value).toEqual([])

    preference.value = 'hybrid'
    expect(matching.matches.value).toBeUndefined()
  })

  it('should send target seniority and invalidate matches when the target changes', async () => {
    const target = ref<CandidateSeniority | ''>('senior')
    const fetchMatches = vi.fn().mockResolvedValue({ matches: [] })
    const matching = useCandidateMatches(ref(['Python']), ref(''), target, ref(''), ref(null), ref(''), fetchMatches)

    await matching.findMatches()
    expect(fetchMatches).toHaveBeenCalledWith(['Python'], '', 'senior', '', null, '', '')
    expect(matching.matches.value).toEqual([])

    target.value = ''
    expect(matching.matches.value).toBeUndefined()
  })

  it('should send a trimmed location and hide matches when it changes', async () => {
    const location = ref(' Greece ')
    const fetchMatches = vi.fn().mockResolvedValue({ matches: [] })
    const matching = useCandidateMatches(ref(['Python']), ref(''), ref(''), location, ref(null), ref(''), fetchMatches)

    await matching.findMatches()
    expect(fetchMatches).toHaveBeenCalledWith(['Python'], '', '', 'Greece', null, '', '')
    expect(matching.matches.value).toEqual([])

    location.value = 'Germany'
    expect(matching.matches.value).toBeUndefined()
  })

  it('should send experience and employment preferences and invalidate matches', async () => {
    const experience = ref<number | null>(6)
    const employment = ref('contract')
    const fetchMatches = vi.fn().mockResolvedValue({ matches: [] })
    const matching = useCandidateMatches(
      ref(['Python']), ref(''), ref(''), ref(''), experience, employment, fetchMatches,
    )

    await matching.findMatches()
    expect(fetchMatches).toHaveBeenCalledWith(['Python'], '', '', '', 6, 'contract', '')
    expect(matching.matches.value).toEqual([])

    experience.value = 8
    employment.value = 'full_time'
    expect(matching.matches.value).toBeUndefined()
  })

  it('should allow a retry after matching fails', async () => {
    const fetchMatches = vi.fn().mockRejectedValueOnce(new Error('Unavailable'))
      .mockResolvedValueOnce({ matches: [] })
    const matching = useCandidateMatches(ref(['Python']), ref(''), ref(''), ref(''), ref(null), ref(''), fetchMatches)

    await matching.findMatches()
    expect(matching.matchesFailed.value).toBe(true)
    await matching.findMatches()
    expect(matching.matchesFailed.value).toBe(false)
  })
})
