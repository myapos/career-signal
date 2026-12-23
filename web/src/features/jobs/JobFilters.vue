<script setup lang="ts">
import { Info, ListFilter, Search } from "@lucide/vue";
import ClearableInput from "@/shared/ClearableInput.vue";
import IconButton from "@/shared/IconButton.vue";
import { useJobFilters } from "@/features/jobs/utils/useJobFilters";
import { listingText } from "@/shared/utils/display";
import type { Provider } from "@/api/types/responses";

import { salaryPeriods } from "@/features/jobs/utils/jobQuery";
import type { JobQuery } from "@/features/jobs/types/jobQuery";

const props = defineProps<{
  providers?: Provider[];
  eligibilityOptions?: string[];
  jobsLoading: boolean;
  activeQuery: JobQuery;
}>();
const emit = defineEmits<{ apply: [query: JobQuery] }>();

const {
  filterOptions,
  filterLabels,
  draft,
  initiallyExpanded,
  updateSearch,
  submitFilters,
  revealInvalidFilter,
  hasSalaryFilter,
} = useJobFilters(
  () => props.activeQuery,
  (query) => emit("apply", query),
);
</script>

<template>
  <form class="search" @submit.prevent="submitFilters">
    <label for="job-search">Title or company</label>
    <div>
      <ClearableInput
        id="job-search"
        clear-label="Clear title or company"
        v-model="draft.q"
        type="search"
        maxlength="120"
        @update:model-value="updateSearch"
      />
      <IconButton
        :icon="Search"
        label="Search"
        type="submit"
        align="end"
      />
    </div>
    <details
      ref="filterPanel"
      class="filters disclosure-reveal"
      :open="initiallyExpanded"
      @invalid.capture="revealInvalidFilter"
    >
      <summary>Filters</summary>
      <div class="filter-grid">
        <div>
          <div class="filter-label">
            <label for="job-company-filter">Company name</label>
            <IconButton
              :icon="Info"
              label="Enter the full company name to match it exactly."
              class="filter-info"
              plain
              tap-tooltip
            />
          </div>
          <input id="job-company-filter" v-model="draft.company" />
        </div>
        <div>
          <div class="filter-label">
            <label for="job-role-filter">Role title</label>
            <IconButton
              :icon="Info"
              label="Enter the full role title to match it exactly."
              class="filter-info"
              plain
              tap-tooltip
            />
          </div>
          <input id="job-role-filter" v-model="draft.role" />
        </div>
        <label v-if="activeQuery.role_family || draft.role_family">
          Role group
          <input v-model="draft.role_family" />
        </label>
        <label
          >Skill mention
          <input v-model="draft.skill" maxlength="80" />
        </label>
        <label>
          Also mentions skill
          <input v-model="draft.skill_with" maxlength="80" />
        </label>
        <label
          >Location
          <input v-model="draft.location" maxlength="120" />
        </label>
        <label
          >Eligible locations
          <select v-model="draft.eligibility">
            <option value="">Any</option>
            <option
              v-if="
                draft.eligibility &&
                !eligibilityOptions?.includes(draft.eligibility)
              "
              :value="draft.eligibility"
            >
              {{ listingText(draft.eligibility) }}
            </option>
            <option
              v-for="label in eligibilityOptions"
              :key="label"
              :value="label"
            >
              {{ listingText(label) }}
            </option>
          </select>
        </label>
        <label
          >Provider
          <select v-model="draft.provider">
            <option value="">Any</option>
            <option
              v-if="
                draft.provider &&
                !providers?.some(
                  (provider) => provider.provider === draft.provider,
                )
              "
              :value="draft.provider"
            >
              {{ draft.provider }}
            </option>
            <option
              v-for="provider in providers"
              :key="provider.provider"
              :value="provider.provider"
            >
              {{ provider.attribution }}
            </option>
          </select>
        </label>
        <label v-for="(options, field) in filterOptions" :key="field">
          {{ filterLabels[field] }}
          <select v-model="draft[field]">
            <option value="">Any</option>
            <option
              v-if="draft[field] && !options.includes(draft[field])"
              :value="draft[field]"
            >
              {{ draft[field].replaceAll("_", " ") }}
            </option>
            <option v-for="option in options" :key="option" :value="option">
              {{ option.replaceAll("_", " ") }}
            </option>
          </select>
        </label>
        <label
          >Observed within
          <select v-model="draft.observed_within_days">
            <option value="">Any time</option>
            <option
              v-for="days in [1, 7, 30, 90]"
              :key="days"
              :value="String(days)"
            >
              {{ days }} {{ days === 1 ? "day" : "days" }}
            </option>
          </select>
        </label>
      </div>
      <fieldset class="salary-filters">
        <legend>Published pay</legend>
        <div class="filter-grid">
          <div>
            <label for="job-minimum-pay">Minimum pay</label>
            <ClearableInput
              id="job-minimum-pay"
              v-model="draft.salary_minimum"
              clear-label="Clear minimum pay"
              inputmode="decimal"
              pattern="[0-9]+([.][0-9]{1,2})?"
            />
          </div>
          <label
            >Currency code
            <input
              v-model.trim="draft.salary_currency"
              placeholder="EUR"
              maxlength="3"
              pattern="[A-Za-z]{3}"
              :required="hasSalaryFilter()"
            />
          </label>
          <label
            >Pay period
            <select v-model="draft.salary_period" :required="hasSalaryFilter()">
              <option value="">Select period</option>
              <option
                v-for="period in salaryPeriods"
                :key="period"
                :value="period"
              >
                Per {{ period }}
              </option>
            </select>
          </label>
        </div>
      </fieldset>
      <IconButton
        :icon="ListFilter"
        label="Apply filters"
        type="submit"
        :disabled="jobsLoading"
      />
    </details>
  </form>
</template>

<style scoped>
.search {
  margin-block: 1rem;
}
.search > div {
  display: flex;
  flex-wrap: wrap;
  gap: 0.6rem;
  margin-top: 0.35rem;
}

.search > div > :deep(.clearable-input) {
  flex: 1;
}

.filters {
  margin-top: 0.75rem;
}
.filters summary {
  cursor: pointer;
}
.filters .filter-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 10rem), 1fr));
  gap: 0.6rem;
  margin-block: 0.6rem;
}
.filter-grid :is(input, select) {
  display: block;
  width: 100%;
}

.filter-label {
  display: flex;
  align-items: center;
  gap: 0.25rem;
}
.filter-label :deep(.filter-info) {
  min-inline-size: 24px;
  min-block-size: 24px;
  padding: 0;
  border-color: transparent;
}
.filter-label :deep(.filter-info:focus-visible) {
  outline: none;
  background: var(--disabled);
}
.filter-label :deep(.filter-info:hover) {
  box-shadow: none;
}
.filter-label :deep(.filter-info svg) {
  inline-size: 14px;
  block-size: 14px;
}

.salary-filters {
  border: 1px solid var(--border);
  border-radius: 0.4rem;
  margin: 0.65rem 0;
  min-inline-size: 0;
  padding: 0.35rem 0.65rem;
}
.salary-filters legend {
  padding-inline: 0.25rem;
}
</style>
