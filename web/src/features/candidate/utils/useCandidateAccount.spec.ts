import { ref } from 'vue'
import { describe, expect, it, vi } from 'vitest'
import { useAccountSession, useCandidateAccount } from '@/features/candidate/utils/useCandidateAccount'

function form() {
  return {
    selectedSkills: ref<string[]>([]),
    experience: ref(''),
    experienceYears: ref<number | null>(null),
    seniority: ref<'mid' | ''>(''),
    domain: ref(''),
    goals: ref(''),
    location: ref(''),
    workPreferences: ref<'remote' | ''>(''),
    employmentPreference: ref<'full_time' | ''>(''),
  }
}

describe('useCandidateAccount', () => {
  it('should preserve edits during save and track saved edits', async () => {
    const fields = form()
    const profile = {
      skills: ['Python'],
      experience: 'Reviewed experience',
      experience_years: 5,
      seniority: 'mid' as const,
      domain: 'Data',
      goals: 'Grow into data engineering',
      location: 'Germany',
      work_policy: 'remote' as const,
      employment_type: 'full_time' as const,
    }
    const api = {
      session: vi.fn().mockResolvedValue({
        enabled: true,
        authenticated: true,
        csrf_token: 'csrf-token',
      }),
      profile: vi.fn().mockResolvedValue(profile),
      save: vi.fn().mockResolvedValue(profile),
      logout: vi.fn().mockResolvedValue(undefined),
      deleteProfile: vi.fn().mockResolvedValue(undefined),
    }
    const account = useCandidateAccount(fields, api)

    await account.load()
    expect(fields.selectedSkills.value).toEqual(['Python'])
    expect(fields.experienceYears.value).toBe(5)

    fields.goals.value = 'Explore data platform roles'
    const pendingSave = account.save()
    fields.goals.value = 'Newer draft'
    await pendingSave
    expect(fields.goals.value).toBe('Newer draft')
    expect(account.saved.value).toBe(false)
    fields.goals.value = profile.goals
    expect(api.save).toHaveBeenCalledWith(
      { ...profile, goals: 'Explore data platform roles' },
      'csrf-token',
    )
    expect(account.saved.value).toBe(true)
    fields.goals.value = 'Unsaved change'
    expect(account.saved.value).toBe(false)

  })

  it('should prevent overlapping account actions and clear the session after deletion', async () => {
    const api = {
      session: vi.fn().mockResolvedValue({ enabled: true, authenticated: true, csrf_token: 'csrf-token' }),
      logout: vi.fn(),
      deleteProfile: vi.fn().mockResolvedValue(undefined),
    }
    const account = useAccountSession(api)
    await account.load()
    const pending = account.deleteProfile()
    await account.logout()
    await pending
    expect(api.logout).not.toHaveBeenCalled()
    expect(api.deleteProfile).toHaveBeenCalledWith('csrf-token')
    expect(account.session.value?.authenticated).toBe(false)
    expect(account.completed.value).toBe('deleted')
  })

  it('should keep profile requests disabled before sign-in', async () => {
    const fields = form()
    const api = {
      session: vi.fn().mockResolvedValue({
        enabled: true,
        authenticated: false,
        csrf_token: null,
      }),
      profile: vi.fn(),
      save: vi.fn(),
      logout: vi.fn(),
      deleteProfile: vi.fn(),
    }
    const account = useCandidateAccount(fields, api)

    await account.load()
    await account.save()

    expect(api.profile).not.toHaveBeenCalled()
    expect(api.save).not.toHaveBeenCalled()
    expect(account.canWrite.value).toBe(false)
  })
})
