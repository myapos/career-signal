import { computed, onMounted, onUnmounted, ref } from 'vue'
import { ApiError, get, startRefresh } from '@/api/client'
import type { RefreshRun, RefreshStatus } from '@/features/refresh/types/refresh'

function active(run: RefreshRun | null) {
  return run?.status === 'running' || run?.status === 'linking'
}

const notices = {
  blocked: 'Sync is unavailable on this connection.',
  in_progress: 'A sync is already running.',
  rate_limited: 'Sync is rate limited. Try again later.',
  unavailable: 'Sync is temporarily unavailable. Try again later.',
  rejected: 'Sync could not be started. Reload the page and try again.',
  progress_unavailable: 'Sync progress is temporarily unavailable.',
  start_unconfirmed: 'Could not confirm that sync started. Try again.',
  partial: 'Some providers could not sync. Open Sync details for their status.',
  failed: 'Sync failed. Open Sync details for provider status.',
}

const noticeSeverity = {
  blocked: 'error',
  in_progress: 'info',
  rate_limited: 'warning',
  unavailable: 'error',
  rejected: 'error',
  progress_unavailable: 'warning',
  start_unconfirmed: 'warning',
  partial: 'warning',
  failed: 'error',
} as const

function issueCode(failure: unknown) {
  const status = failure instanceof ApiError ? failure.status : undefined
  switch (status) {
    case 401:
    case 403:
      return 'blocked'
    case 409:
      return 'in_progress'
    case 400:
    case 422:
      return 'rejected'
    case 429:
      return 'rate_limited'
    case 503:
      return 'unavailable'
  }
}

export function useRefresh(onFinished: () => void) {
  const run = ref<RefreshRun | null>(null)
  const startIssue = ref<keyof typeof notices>()
  const progressIssue = ref<keyof typeof notices>()
  const toastIssue = ref<keyof typeof notices>()
  const toast = computed(() => toastIssue.value ? notices[toastIssue.value] : '')
  const toastSeverity = computed(() => toastIssue.value ? noticeSeverity[toastIssue.value] : 'info')
  const error = computed(() => {
    const issue = startIssue.value ?? progressIssue.value
    return issue ? notices[issue] : ''
  })

  function dismissToast() {
    toastIssue.value = undefined
  }
  const submitting = ref(false)
  const startingFirstSync = ref(false)
  const busy = computed(() => submitting.value || active(run.value))
  let timer: ReturnType<typeof setTimeout> | undefined
  let disposed = false
  let version = 0
  let key: string | undefined

  function update(latest: RefreshRun | null, requested = false) {
    const previous = run.value
    run.value = latest
    if (latest && !active(latest) && (
      (previous && (active(previous) || previous.id !== latest.id)) || requested
    )) {
      if (toastIssue.value === 'in_progress') dismissToast()
      if (latest.status === 'failed' || latest.status === 'partial') {
        toastIssue.value = latest.status
      }
      onFinished()
    }
  }

  function schedule() {
    if (!disposed && active(run.value)) {
      timer = setTimeout(() => void poll(), 1000)
    }
  }

  async function poll(onMount = false) {
    const request = ++version
    try {
      const result = await get<RefreshStatus>('/refresh')
      if (disposed || version !== request) return
      if (progressIssue.value && toastIssue.value === progressIssue.value) dismissToast()
      progressIssue.value = undefined
      const requested = key !== undefined && result.run?.id === key
      if (requested) {
        key = undefined
        startIssue.value = undefined
        dismissToast()
      }
      const competingRun = startIssue.value === 'in_progress' && result.run !== null
      if (competingRun) startIssue.value = undefined
      update(result.run, requested || competingRun)
      if (onMount && !result.run) void submit(true)
    } catch (failure) {
      if (!disposed && version === request && (onMount || active(run.value))) {
        const issue = issueCode(failure) ?? 'progress_unavailable'
        if (issue !== progressIssue.value) toastIssue.value = issue
        progressIssue.value = issue
        if (issue === 'blocked') run.value = null
      }
    } finally {
      if (version === request) schedule()
    }
  }

  async function submit(firstRun: boolean) {
    if (busy.value) {
      toastIssue.value = 'in_progress'
      return
    }
    ++version
    clearTimeout(timer)
    submitting.value = true
    startingFirstSync.value = firstRun
    startIssue.value = undefined
    progressIssue.value = undefined
    dismissToast()
    try {
      key ??= crypto.randomUUID()
      const latest = await startRefresh<RefreshRun>(key, firstRun)
      if (disposed) return
      key = undefined
      update(latest, true)
    } catch (failure) {
      if (disposed) return
      const issue = issueCode(failure) ?? 'start_unconfirmed'
      startIssue.value = issue
      toastIssue.value = issue
      if (issue === 'start_unconfirmed' || issue === 'in_progress') await poll()
      return
    } finally {
      submitting.value = false
    }
    schedule()
  }

  function syncNow() {
    return submit(false)
  }

  onMounted(() => void poll(true))
  onUnmounted(() => {
    disposed = true
    clearTimeout(timer)
  })

  const detailsOpen = ref(false)
  const hasIssue = computed(() => Boolean(error.value) ||
    run.value?.status === 'partial' || run.value?.status === 'failed')

  return { run, error, busy, startingFirstSync, syncNow, toast, toastSeverity, dismissToast, detailsOpen, hasIssue }
}
