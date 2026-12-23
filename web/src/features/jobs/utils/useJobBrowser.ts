import { computed, ref } from "vue";
import { get } from "@/api/client";
import type { JobPage } from "@/api/types/responses";
import { emptyQuery, readJobQuery } from "@/features/jobs/utils/jobQuery";
import type { JobQuery } from "@/features/jobs/types/jobQuery";

export const jobPageSize = 25;

export function useJobBrowser(initialSearch: string) {
  const page = ref<JobPage>();
  const query = ref(readJobQuery(initialSearch));
  const displayedQuery = ref({ ...emptyQuery });
  const canClear = computed(() => Object.values(query.value).some(Boolean));
  const offset = ref(0);
  const requestedOffset = ref(0);
  const jobsLoading = ref(true);
  const jobsError = ref<string>();
  let latestRequest = 0;

  async function loadJobs(nextOffset = 0) {
    const request = ++latestRequest;
    jobsLoading.value = true;
    jobsError.value = undefined;
    requestedOffset.value = nextOffset;
    const requestedQuery = { ...query.value };
    const minimumFeedback = page.value?.jobs.length
      ? new Promise<void>((resolve) => setTimeout(resolve, 220))
      : undefined;
    try {
      const params = new URLSearchParams({
        ...requestedQuery,
        limit: String(jobPageSize),
        offset: String(nextOffset),
      });
      if (!requestedQuery.salary_minimum) params.delete("salary_minimum");
      if (!requestedQuery.observed_within_days)
        params.delete("observed_within_days");
      const result = await get<JobPage>("/jobs?" + params).finally(
        () => minimumFeedback,
      );
      if (request === latestRequest) {
        page.value = result;
        displayedQuery.value = requestedQuery;
        offset.value = nextOffset;
        return true;
      }
    } catch (error) {
      if (request === latestRequest)
        jobsError.value =
          error instanceof Error ? error.message : "Request failed";
    } finally {
      if (request === latestRequest) jobsLoading.value = false;
    }
    return false;
  }

  function applyQuery(filters: JobQuery) {
    query.value = {
      ...filters,
      q: filters.q.trim(),
      location: filters.location.trim(),
      company: filters.company.trim(),
    };
    return loadJobs();
  }

  return {
    page, query, displayedQuery, canClear, offset, requestedOffset,
    jobsLoading, jobsError, loadJobs, applyQuery,
  };
}
