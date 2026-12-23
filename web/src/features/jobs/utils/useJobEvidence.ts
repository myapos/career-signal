import { computed, ref, watch } from 'vue'
import { get } from '@/api/client'
import type { JobDetail } from '@/api/types/responses'

export function useJobEvidence(jobId: () => string) {
  const detail = ref<JobDetail>()
  const failed = ref(false)
  let detailRequest = 0

  const sourceGroups = computed(() => {
    const sources = [...(detail.value?.sources ?? [])].sort(
      (a, b) => Date.parse(b.observed_at) - Date.parse(a.observed_at),
    )
    const groups = new Map<string, JobDetail['sources']>()
    for (const source of sources) {
      const key = JSON.stringify([source.provider_id, source.external_id || source.source_url])
      const group = groups.get(key)
      if (group) group.push(source)
      else groups.set(key, [source])
    }
    return Array.from(groups.values(), ([latest, ...history]) => ({ latest, history }))
  })

  async function loadDetail() {
    const request = ++detailRequest
    detail.value = undefined
    failed.value = false
    try {
      const result = await get<JobDetail>('/jobs/' + encodeURIComponent(jobId()))
      if (request === detailRequest) detail.value = result
    } catch {
      if (request === detailRequest) failed.value = true
    }
  }

  watch(jobId, loadDetail, { immediate: true })

  return { detail, failed, sourceGroups, loadDetail }
}
