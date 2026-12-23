// @vitest-environment jsdom
import { createApp, reactive, ref } from 'vue'
import { afterEach, describe, expect, it, vi } from 'vitest'
import * as api from '@/api/client'
import { useJobBrowserView } from '@/features/jobs/utils/useJobBrowserView'

describe('job browser view state', () => {
  afterEach(() => vi.restoreAllMocks())

  it('should reload on a new refresh revision and keep query results distinct from an empty market', async () => {
    const get = vi.spyOn(api, 'get').mockResolvedValue({ jobs: [], total: 0 })
    const options = reactive<{ refreshRevision: number; currentJobCount?: number }>({ refreshRevision: 0 })
    let view!: ReturnType<typeof useJobBrowserView>
    const app = createApp({
      setup() {
        view = useJobBrowserView('?q=Python', options, ref())
        return () => null
      },
    })
    app.mount(document.createElement('div'))
    try {
      await vi.waitFor(() => expect(view.jobsLoading.value).toBe(false))
      expect(view.activeFilters.value).toHaveLength(1)
      expect(view.noCurrentJobs.value).toBe(false)
      options.refreshRevision++
      await vi.waitFor(() => expect(get).toHaveBeenCalledTimes(2))
      expect(get.mock.calls.map(([url]) => new URLSearchParams(url.split('?')[1]).get('q')))
        .toEqual(['Python', 'Python'])
      options.currentJobCount = 0
      expect(view.noCurrentJobs.value).toBe(true)
    } finally {
      app.unmount()
    }
  })
})
