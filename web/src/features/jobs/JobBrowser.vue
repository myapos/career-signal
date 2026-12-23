<script setup lang="ts">
import LoadingRows from '@/shared/LoadingRows.vue'
import { ChevronLeft, ChevronRight, FilterX, Info } from '@lucide/vue'
import IconButton from '@/shared/IconButton.vue'
import RetryAlert from '@/shared/RetryAlert.vue'
import { computed, onMounted, ref, watch } from "vue";
import type { Provider } from "@/api/types/responses";
import { listingText } from "@/shared/utils/display";
import JobEvidence from "@/features/jobs/JobEvidence.vue";
import JobFilters from "@/features/jobs/JobFilters.vue";
import { jobFilterDescription } from "@/features/jobs/utils/jobFilterDescription";
import { useJobBrowserActions } from "@/features/jobs/utils/useJobBrowserActions";
import { publishedPay } from "@/features/jobs/utils/publishedPay";
import { jobPageSize, useJobBrowser } from "@/features/jobs/utils/useJobBrowser";

const props = defineProps<{
  providers?: Provider[];
  eligibilityOptions?: string[];
  currentJobCount?: number;
  refreshRevision?: number;
}>();
const heading = ref<HTMLHeadingElement>();
const {
  page, query, displayedQuery, canClear, offset, requestedOffset,
  jobsLoading, jobsError, loadJobs, applyQuery,
} = useJobBrowser(window.location.search);
const activeFilters = computed(() => jobFilterDescription(displayedQuery.value, props.providers));
const noCurrentJobs = computed(() => props.currentJobCount === 0 ||
  (props.currentJobCount === undefined && !activeFilters.value.length));
const { selectedJob, openDetails, closeDetails, changePage, search, clearFilters } =
  useJobBrowserActions(heading, query, loadJobs, applyQuery);

onMounted(() => void loadJobs());
watch(() => props.refreshRevision, () => void loadJobs());
</script>

<template>
  <section class="panel" aria-labelledby="job-heading">
    <h2 id="job-heading" ref="heading" tabindex="-1">Browse jobs</h2>
    <JobFilters
      :providers="providers"
      :eligibility-options="eligibilityOptions"
      :jobs-loading="jobsLoading"
      :active-query="query"
      @apply="search"
    />
    <LoadingRows v-if="jobsLoading && !page" label="Loading jobs…" />
    <RetryAlert
      v-if="jobsError"
      :severity="page ? 'warning' : 'error'"
      retry-label="Retry loading jobs"
      @retry="loadJobs(requestedOffset)"
    >
      Jobs could not be loaded.<template v-if="page"> Showing the previous results.</template>
    </RetryAlert>
    <div v-if="page || canClear" class="results-bar">
      <p v-if="page" role="status" class="results-count">
        <template v-if="page.total !== undefined">
          {{ page.total.toLocaleString() }}
          {{ page.total === 1 ? "matching job" : "matching jobs" }}
        </template>
        <template v-else
          >{{ page.jobs.length.toLocaleString() }} shown</template
        >
      </p>
      <IconButton
        v-if="canClear"
        :icon="FilterX"
        label="Clear filters"
        align="end"
        plain
        @click="clearFilters"
      />
    </div>
    <ul
      v-if="activeFilters.length"
      class="active-filters"
      aria-label="Applied filters"
    >
      <li v-for="filter in activeFilters" :key="filter.key">
        {{ filter.label }}: {{ filter.value }}
      </li>
    </ul>
    <p v-if="page && !page.jobs.length && !jobsError" role="status">
      <template v-if="page.total">There are no jobs on this page.</template>
      <template v-else-if="noCurrentJobs">
        No jobs are available yet. Use Sync now to fetch listings from providers.
      </template>
      <template v-else>No jobs match your search. Try changing or clearing the filters.</template>
    </p>
    <ul v-else-if="page?.jobs.length" class="jobs" :aria-busy="jobsLoading">
      <li v-for="job in page.jobs" :key="job.id">
        <IconButton
          :icon="Info"
          :label="`View job details for ${listingText(job.title)}`"
          tooltip="View job details"
          class="job-link"
          aria-haspopup="dialog"
          @click="openDetails(job.id, $event)"
        >
          {{ listingText(job.title) }}
        </IconButton>
        <span class="job-company">{{
          job.company ? listingText(job.company) : "Company unavailable"
        }}</span>
        <small v-if="publishedPay(job)" class="job-meta">{{ publishedPay(job) }}</small>
        <small
          v-if="
            job.location_text || job.eligibility_text ||
            (job.work_policy && job.work_policy !== 'unknown') ||
            job.stale
          "
          class="job-meta"
        >
          <span v-if="job.eligibility_text" class="eligibility-label">
            Eligible locations: {{ listingText(job.eligibility_text) }}
          </span>
          <span v-if="job.location_text">{{
            listingText(job.location_text)
          }}</span>
          <span v-if="job.work_policy && job.work_policy !== 'unknown'">{{
            job.work_policy
          }}</span>
          <span v-if="job.stale">Stale data</span>
        </small>
      </li>
    </ul>
    <nav
      v-if="page && (page.jobs.length || offset > 0)"
      class="pagination"
      aria-label="Job results pages"
    >
      <span v-if="page.jobs.length" class="results-range">
        {{ (offset + 1).toLocaleString() }}–{{
          (offset + page.jobs.length).toLocaleString()
        }}
        <template v-if="page.total !== undefined">
          of {{ page.total.toLocaleString() }}</template
        >
      </span>
      <IconButton
        :icon="ChevronLeft"
        label="Previous page"
        align="end"
        :disabled="jobsLoading || !!jobsError || offset === 0"
        @click="changePage(Math.max(0, offset - jobPageSize))"
      />
      <IconButton
        :icon="ChevronRight"
        label="Next page"
        align="end"
        :disabled="jobsLoading || !!jobsError || page.next_offset === null"
        @click="page.next_offset !== null && changePage(page.next_offset)"
      />
    </nav>

    <JobEvidence
      v-if="selectedJob"
      :job-id="selectedJob"
      :providers="providers"
      @close="closeDetails"
    />
  </section>
</template>

<style scoped>
.jobs {
  padding: 0;
  list-style: none;
}
.jobs li {
  border-top: 1px solid var(--border);
  padding-block: 0.75rem;
}
.job-company {
  display: block;
}

.jobs {
  opacity: 1;
  transition: opacity 140ms ease-out;
}

.jobs[aria-busy="true"] {
  opacity: 0.72;
  transition-duration: 0ms;
}

@media (prefers-reduced-motion: reduce) {
  .jobs {
    transition-duration: 0ms;
  }
}

.results-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: .35rem .7rem;
}

.results-bar { justify-content: space-between; margin-block: .6rem; }
.results-count { margin: 0; font-weight: 650; }
.results-range { margin-inline-end: auto; }
.pagination {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.6rem;
  margin-top: 0.35rem;
}
.active-filters {
  display: flex;
  flex-wrap: wrap;
  gap: .35rem;
  padding: 0;
  margin-block: 0 .6rem;
  list-style: none;
}
.active-filters li {
  padding: .18rem .55rem;
  border: 1px solid var(--border);
  border-radius: .4rem;
  font-size: .85rem;
}

.job-meta, .results-range { color: var(--muted); }

.jobs .job-meta { display: flex; flex-wrap: wrap; gap: .2rem .75rem; }

.job-meta .eligibility-label {
  display: -webkit-box;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
  overflow: hidden;
}
</style>
