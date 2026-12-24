import { computed, ref, type Ref } from 'vue'
import { deleteWithCsrf, get, postWithCsrf, putJsonWithCsrf } from '@/api/client'
import type { CandidateSeniority } from '@/features/candidate/types/seniority'
import type { CandidateWorkPolicy } from '@/features/candidate/types/workPolicy'

type CandidateEmploymentType =
  | ''
  | 'full_time'
  | 'part_time'
  | 'contract'
  | 'freelance'
  | 'internship'
  | 'temporary'

interface CandidateProfileData {
  skills: string[]
  experience: string
  experience_years: number | null
  seniority: CandidateSeniority | ''
  domain: string
  goals: string
  location: string
  work_policy: CandidateWorkPolicy | ''
  employment_type: CandidateEmploymentType
}

interface AuthSession {
  enabled: boolean
  authenticated: boolean
  email?: string | null
  csrf_token: string | null
}

interface CandidateProfileForm {
  selectedSkills: Ref<string[]>
  experience: Ref<string>
  experienceYears: Ref<number | null>
  seniority: Ref<CandidateSeniority | ''>
  domain: Ref<string>
  goals: Ref<string>
  location: Ref<string>
  workPreferences: Ref<CandidateWorkPolicy | ''>
  employmentPreference: Ref<CandidateEmploymentType>
}

interface CandidateAccountApi {
  session(): Promise<AuthSession>
  profile(): Promise<CandidateProfileData | null>
  save(data: CandidateProfileData, csrfToken: string): Promise<CandidateProfileData>
  logout(csrfToken: string): Promise<void>
  deleteProfile(csrfToken: string): Promise<void>
}

const defaultApi: CandidateAccountApi = {
  session: () => get<AuthSession>('/auth/session'),
  profile: () => get<CandidateProfileData | null>('/candidate/profile'),
  save: (data, token) => putJsonWithCsrf('/candidate/profile', data, token),
  logout: (token) => postWithCsrf('/auth/logout', token),
  deleteProfile: (token) => deleteWithCsrf('/candidate/profile', token),
}

export function useAccountSession(
  api: Pick<CandidateAccountApi, 'session' | 'logout' | 'deleteProfile'> = defaultApi,
) {
  const session = ref<AuthSession>()
  const loading = ref(false)
  const loadFailed = ref(false)
  const signingOut = ref(false)
  const signOutFailed = ref(false)
  const canWrite = computed(() =>
    Boolean(session.value?.authenticated && session.value.csrf_token),
  )

  async function load() {
    if (loading.value || signingOut.value) return
    loading.value = true
    loadFailed.value = false
    try {
      session.value = await api.session()
    } catch {
      session.value = undefined
      loadFailed.value = true
      loading.value = false
      return
    }
    loading.value = false
  }

  async function endSession(removeProfile: boolean) {
    const csrfToken = session.value?.csrf_token
    if (!csrfToken || !session.value?.authenticated || signingOut.value || loading.value) return
    signingOut.value = true
    signOutFailed.value = false
    try {
      if (removeProfile) await api.deleteProfile(csrfToken)
      else await api.logout(csrfToken)
      session.value = {
        enabled: session.value.enabled,
        authenticated: false,
        csrf_token: null,
      }
      completed.value = removeProfile ? 'deleted' : 'signed-out'
    } catch {
      signOutFailed.value = true
    } finally {
      signingOut.value = false
    }
  }

  const completed = ref<'deleted' | 'signed-out'>()
  return {
    session, loading, loadFailed, signingOut, signOutFailed, canWrite, load, completed,
    logout: () => endSession(false),
    deleteProfile: () => endSession(true),
  }
}

export function useCandidateAccount(
  form: CandidateProfileForm,
  api: CandidateAccountApi = defaultApi,
) {
  const { session, loadFailed, canWrite, load: loadSession, signingOut, signOutFailed, logout, completed } = useAccountSession(api)
  const loading = ref(false)
  const profileFailed = ref(false)
  const saving = ref(false)
  const saveFailed = ref(false)
  const savedSnapshot = ref<string>()
  const saved = computed(() =>
    savedSnapshot.value !== undefined
    && savedSnapshot.value === JSON.stringify(currentProfile()),
  )
  function currentProfile(): CandidateProfileData {
    return {
      skills: [...form.selectedSkills.value],
      experience: form.experience.value,
      experience_years: form.experienceYears.value,
      seniority: form.seniority.value,
      domain: form.domain.value,
      goals: form.goals.value,
      location: form.location.value,
      work_policy: form.workPreferences.value,
      employment_type: form.employmentPreference.value,
    }
  }

  function applyProfile(profile: CandidateProfileData) {
    form.selectedSkills.value = [...profile.skills]
    form.experience.value = profile.experience
    form.experienceYears.value = profile.experience_years
    form.seniority.value = profile.seniority
    form.domain.value = profile.domain
    form.goals.value = profile.goals
    form.location.value = profile.location
    form.workPreferences.value = profile.work_policy
    form.employmentPreference.value = profile.employment_type
  }

  async function load() {
    if (loading.value || saving.value) return
    loading.value = true
    profileFailed.value = false
    await loadSession()
    if (session.value?.authenticated) {
      try {
        const profile = await api.profile()
        if (profile) applyProfile(profile)
      } catch {
        profileFailed.value = true
      }
    }
    loading.value = false
  }

  async function save() {
    const csrfToken = session.value?.csrf_token
    if (!csrfToken || !canWrite.value || loading.value || profileFailed.value || saving.value) return
    saving.value = true
    saveFailed.value = false
    try {
      const submitted = currentProfile()
      const profile = await api.save(submitted, csrfToken)
      if (JSON.stringify(currentProfile()) === JSON.stringify(submitted)) applyProfile(profile)
      savedSnapshot.value = JSON.stringify(profile)
    } catch {
      saveFailed.value = true
    } finally {
      saving.value = false
    }
  }

  return {
    session, loading, loadFailed, profileFailed, saving, saveFailed, saved,
    canWrite, load, save, signingOut, signOutFailed, logout, completed,
  }
}
