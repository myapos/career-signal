// @vitest-environment jsdom
import { createApp, defineComponent, h } from 'vue'
import { afterEach, describe, expect, it, vi } from 'vitest'
import * as api from '@/api/client'
import type { RefreshRun } from '@/features/refresh/types/refresh'
import { useRefresh } from '@/features/refresh/utils/useRefresh'

describe('dashboard refresh', () => {
  const running: RefreshRun = {
    id: 'fixture', status: 'running', providers: {},
  }
  const done: RefreshRun = { ...running, status: 'partial' }

  function mountRefresh(finished: () => void) {
    let controls!: ReturnType<typeof useRefresh>
    const app = createApp(defineComponent({
      setup() {
        controls = useRefresh(finished)
        return () => h('div')
      },
    }))
    app.mount(document.createElement('div'))
    return { controls, unmount: () => app.unmount() }
  }

  afterEach(() => {
    vi.restoreAllMocks()
    vi.useRealTimers()
  })

  it('should read status on mount and reload data after explicit sync finishes', async () => {
    vi.useFakeTimers()
    const get = vi.spyOn(api, 'get').mockResolvedValueOnce({ run: done })
      .mockResolvedValue({ run: done })
    const start = vi.spyOn(api, 'startRefresh').mockResolvedValue(running)
    const finished = vi.fn()
    const { controls, unmount } = mountRefresh(finished)
    try {
      await vi.advanceTimersByTimeAsync(0)
      expect(get).toHaveBeenCalledWith('/refresh')
      expect(start).not.toHaveBeenCalled()
      await vi.advanceTimersByTimeAsync(10_000)
      expect(get).toHaveBeenCalledTimes(1)
      await controls.syncNow()
      expect(controls.busy.value).toBe(true)
      await vi.advanceTimersByTimeAsync(1000)
      expect(controls.run.value?.status).toBe('partial')
      expect(controls.hasIssue.value).toBe(true)
      expect(controls.toast.value).toContain('Some providers could not sync.')
      expect(controls.toastSeverity.value).toBe('warning')
      expect(controls.busy.value).toBe(false)
      expect(finished).toHaveBeenCalledOnce()
      await vi.advanceTimersByTimeAsync(10_000)
      expect(get).toHaveBeenCalledTimes(2)
      expect(finished).toHaveBeenCalledOnce()
    } finally { unmount() }
    expect(vi.getTimerCount()).toBe(0)
  })

  it('should start the first sync automatically and stop polling when it finishes', async () => {
    vi.useFakeTimers()
    const get = vi.spyOn(api, 'get').mockResolvedValueOnce({ run: null })
      .mockResolvedValue({ run: done })
    const start = vi.spyOn(api, 'startRefresh').mockResolvedValue(running)
    const finished = vi.fn()
    const { controls, unmount } = mountRefresh(finished)
    try {
      await vi.advanceTimersByTimeAsync(0)
      expect(start).toHaveBeenCalledExactlyOnceWith(expect.any(String), true)
      expect(controls.startingFirstSync.value).toBe(true)
      expect(controls.busy.value).toBe(true)
      await vi.advanceTimersByTimeAsync(1000)
      expect(finished).toHaveBeenCalledOnce()
      expect(controls.busy.value).toBe(false)
      await vi.advanceTimersByTimeAsync(10_000)
      expect(get).toHaveBeenCalledTimes(2)
    } finally { unmount() }
  })

  it('should allow a manual sync after the initial status request fails', async () => {
    vi.useFakeTimers()
    vi.spyOn(api, 'get').mockRejectedValue(new Error('Connection lost'))
    const start = vi.spyOn(api, 'startRefresh').mockResolvedValue(running)
    const { controls, unmount } = mountRefresh(vi.fn())
    try {
      await vi.advanceTimersByTimeAsync(0)
      expect(controls.toast.value).toBe('Sync progress is temporarily unavailable.')
      await controls.syncNow()
      expect(start).toHaveBeenCalledExactlyOnceWith(expect.any(String), false)
      expect(controls.busy.value).toBe(true)
    } finally { unmount() }
  })

  it.each([
    [403, 'Sync is unavailable on this connection.'],
    [422, 'Sync could not be started. Reload the page and try again.'],
    [429, 'Sync is rate limited. Try again later.'],
    [503, 'Sync is temporarily unavailable. Try again later.'],
  ])('should show a safe message for rejected sync status %s', async (status, message) => {
    vi.useFakeTimers()
    const get = vi.spyOn(api, 'get').mockResolvedValue({ run: done })
    vi.spyOn(api, 'startRefresh').mockRejectedValue(new api.ApiError(status, 'Internal details'))
    const { controls, unmount } = mountRefresh(vi.fn())
    try {
      await vi.advanceTimersByTimeAsync(0)
      await controls.syncNow()
      expect(controls.toast.value).toBe(message)
      expect(controls.error.value).toBe(message)
      expect(controls.toastSeverity.value).toBe(status === 429 ? 'warning' : 'error')
      expect(get).toHaveBeenCalledOnce()
      controls.dismissToast()
      expect(controls.toast.value).toBe('')
    } finally { unmount() }
  })

  it('should explain why a second click cannot start another sync', async () => {
    vi.useFakeTimers()
    vi.spyOn(api, 'get').mockResolvedValue({ run: running })
    const start = vi.spyOn(api, 'startRefresh')
    const { controls, unmount } = mountRefresh(vi.fn())
    try {
      await vi.advanceTimersByTimeAsync(0)
      await controls.syncNow()
      expect(controls.toast.value).toBe('A sync is already running.')
      expect(controls.toastSeverity.value).toBe('info')
      expect(start).not.toHaveBeenCalled()
    } finally { unmount() }
  })

  it('should reuse the same idempotency key after a connection error', async () => {
    vi.useFakeTimers()
    vi.spyOn(api, 'get').mockResolvedValueOnce({ run: done })
      .mockResolvedValue({ run: null })
    const start = vi.spyOn(api, 'startRefresh')
      .mockRejectedValueOnce(new Error('Connection lost'))
      .mockResolvedValue(running)
    const { controls, unmount } = mountRefresh(vi.fn())
    try {
      await vi.advanceTimersByTimeAsync(0)
      await controls.syncNow()
      expect(controls.toast.value).toBe('Could not confirm that sync started. Try again.')
      await controls.syncNow()
      expect(start.mock.calls[0]).toEqual(start.mock.calls[1])
      expect(controls.error.value).toBe('')
    } finally { unmount() }
  })

  it('should reload data when a competing sync finishes before the status check', async () => {
    vi.useFakeTimers()
    const completed: RefreshRun = { ...running, status: 'completed' }
    vi.spyOn(api, 'get').mockRejectedValueOnce(new Error('Connection lost'))
      .mockResolvedValueOnce({ run: completed })
    vi.spyOn(api, 'startRefresh').mockRejectedValue(new api.ApiError(409))
    const finished = vi.fn()
    const { controls, unmount } = mountRefresh(finished)
    try {
      await vi.advanceTimersByTimeAsync(0)
      await controls.syncNow()
      expect(finished).toHaveBeenCalledOnce()
      expect(controls.error.value).toBe('')
      expect(controls.toast.value).toBe('')
      expect(controls.busy.value).toBe(false)
    } finally { unmount() }
  })
})
