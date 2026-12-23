import { nextTick, ref, type Ref } from "vue";
import { emptyQuery } from "@/features/jobs/utils/jobQuery";
import type { JobQuery } from "@/features/jobs/types/jobQuery";

export function useJobBrowserActions(
  heading: Ref<HTMLHeadingElement | undefined>,
  query: Ref<JobQuery>,
  loadJobs: (offset: number) => Promise<boolean>,
  applyQuery: (filters: JobQuery) => Promise<boolean>,
) {
  const selectedJob = ref<string>();
  let detailsTrigger: HTMLElement | null = null;

  function openDetails(id: string, event: MouseEvent) {
    detailsTrigger = event.currentTarget as HTMLElement;
    selectedJob.value = id;
  }

  async function closeDetails() {
    const trigger = detailsTrigger;
    detailsTrigger = null;
    selectedJob.value = undefined;
    await nextTick();
    if (trigger?.isConnected) trigger.focus();
    else heading.value?.focus();
  }

  async function changePage(nextOffset: number) {
    if (await loadJobs(nextOffset)) {
      heading.value?.focus();
    }
  }

  function search(filters: JobQuery) {
    void applyQuery(filters);
    selectedJob.value = undefined;
    const params = new URLSearchParams();
    for (const [key, value] of Object.entries(query.value)) {
      if (value) params.set(key, value);
    }
    window.history.replaceState(null, "", params.size ? "?" + params : "/");
  }

  async function clearFilters() {
    search(emptyQuery);
    await nextTick();
    heading.value?.focus();
  }

  return { selectedJob, openDetails, closeDetails, changePage, search, clearFilters };
}
