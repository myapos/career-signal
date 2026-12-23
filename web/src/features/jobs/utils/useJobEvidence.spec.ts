import { effectScope, nextTick, ref } from 'vue'
import { afterEach, beforeEach, describe, expect, it, type MockInstance, vi } from 'vitest'
import * as api from '@/api/client'
import type { JobDetail } from '@/api/types/responses'
import { useJobEvidence } from '@/features/jobs/utils/useJobEvidence'

const detail: JobDetail = {
  job: { id: 'fixture', title: 'Engineer', company: 'Fictional Labs' },
  current_display: null,
  sources: [
    { id: 'old', provider_id: 'a', external_id: '123', source_url: 'https://example.test/a', observed_at: '2026-01-01' },
    { id: 'other', provider_id: 'b', external_id: '123', source_url: 'https://example.test/b', observed_at: '2026-01-02' },
    { id: 'new', provider_id: 'a', external_id: '123', source_url: 'https://example.test/a', observed_at: '2026-01-03' },
  ],
}

describe('useJobEvidence', () => {
  let getDetail: MockInstance<typeof api.get>

  beforeEach(() => {
    getDetail = vi.spyOn(api, 'get').mockRejectedValue(new Error('Unexpected API request'))
  })

  afterEach(() => getDetail.mockRestore())

  it('should group observations by provider and listing and put the newest first', async () => {
    getDetail.mockResolvedValue(detail)
    const scope = effectScope()
    try {
      const evidence = scope.run(() => useJobEvidence(() => 'fixture/job'))!
      await vi.waitFor(() => expect(evidence.sourceGroups.value).toHaveLength(2))
      expect(getDetail).toHaveBeenCalledWith('/jobs/fixture%2Fjob')
      expect(evidence.sourceGroups.value.map(({ latest, history }) => [
        latest.id, ...history.map((item) => item.id),
      ])).toEqual([['new', 'old'], ['other']])
    } finally {
      scope.stop()
    }
  })

  it('should load a changed job and clear an error when a retry succeeds', async () => {
    getDetail.mockResolvedValueOnce(detail)
      .mockRejectedValueOnce(new Error('Unavailable'))
      .mockResolvedValueOnce({ ...detail, job: { ...detail.job, id: 'updated' } })
    const jobId = ref('fixture')
    const scope = effectScope()
    try {
      const evidence = scope.run(() => useJobEvidence(() => jobId.value))!
      await vi.waitFor(() => expect(evidence.detail.value?.job.id).toBe('fixture'))
      jobId.value = 'updated'
      await nextTick()
      expect(evidence.detail.value).toBeUndefined()
      await vi.waitFor(() => expect(evidence.failed.value).toBe(true))

      await evidence.loadDetail()
      expect(evidence.failed.value).toBe(false)
      expect(evidence.detail.value?.job.id).toBe('updated')
      expect(getDetail).toHaveBeenLastCalledWith('/jobs/updated')
    } finally {
      scope.stop()
    }
  })
})
