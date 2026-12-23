import { computed, onMounted, watch, type Ref } from 'vue'
import type { Provider } from '@/api/types/responses'
import { jobFilterDescription } from '@/features/jobs/utils/jobFilterDescription'
import { useJobBrowserActions } from '@/features/jobs/utils/useJobBrowserActions'
import { useJobBrowser } from '@/features/jobs/utils/useJobBrowser'

export function useJobBrowserView(
  initialSearch: string,
  props: { providers?: Provider[]; currentJobCount?: number; refreshRevision?: number },
  heading: Ref<HTMLHeadingElement | undefined>,
) {
  const {
    page, query, displayedQuery, canClear, offset, requestedOffset,
    jobsLoading, jobsError, loadJobs, applyQuery,
  } = useJobBrowser(initialSearch)
  const activeFilters = computed(() => jobFilterDescription(displayedQuery.value, props.providers))
  const noCurrentJobs = computed(() => props.currentJobCount === 0 ||
    (props.currentJobCount === undefined && !activeFilters.value.length))
  const { selectedJob, openDetails, closeDetails, changePage, search, clearFilters } =
    useJobBrowserActions(heading, query, loadJobs, applyQuery)

  onMounted(() => void loadJobs())
  watch(() => props.refreshRevision, () => void loadJobs())

  return {
    page, canClear, query, offset, requestedOffset, jobsLoading, jobsError, loadJobs,
    activeFilters, noCurrentJobs, selectedJob, openDetails, closeDetails, changePage,
    search, clearFilters,
  }
}
