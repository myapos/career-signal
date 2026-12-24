// @vitest-environment jsdom
import { createApp } from 'vue'
import { afterEach, describe, expect, it, vi } from 'vitest'
import * as api from '@/api/client'
import { useDashboard } from '@/utils/useDashboard'

describe('dashboard view state', () => {
  afterEach(() => vi.restoreAllMocks())

  function mountDashboard(path: string) {
    let dashboard!: ReturnType<typeof useDashboard>
    const app = createApp({
      setup() {
        dashboard = useDashboard(path)
        return () => null
      },
    })
    app.mount(document.createElement('div'))
    return { dashboard, unmount: () => app.unmount() }
  }

  it('should open My Account without requesting market data', () => {
    const get = vi.spyOn(api, 'get').mockResolvedValue(undefined)
    const { dashboard, unmount } = mountDashboard('/account/')
    try {
      expect(dashboard.title).toBe('CareerSignal · My Account')
      expect(dashboard.isAccount).toBe(true)
      expect(get).not.toHaveBeenCalled()
    } finally {
      unmount()
    }
  })

  it('should skip market requests on the watchlist', () => {
    const get = vi.spyOn(api, 'get').mockResolvedValue(undefined)
    const { dashboard, unmount } = mountDashboard('/watchlist/')
    try {
      expect(dashboard.title).toBe('CareerSignal · Watchlist')
      expect(get).not.toHaveBeenCalled()
    } finally {
      unmount()
    }
  })

  it('should load the market on mount and advance the jobs refresh revision after sync', () => {
    const get = vi.spyOn(api, 'get').mockResolvedValue(undefined)
    const { dashboard, unmount } = mountDashboard('/market/')
    try {
      expect(dashboard.isMarket).toBe(true)
      expect(get.mock.calls.map(([url]) => url)).toEqual(['/providers', '/market/summary'])
      dashboard.refreshDashboard()
      expect(dashboard.refreshRevision.value).toBe(1)
      expect(get).toHaveBeenCalledTimes(4)
    } finally {
      unmount()
    }
  })
})
