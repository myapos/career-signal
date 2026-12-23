import { reactive, ref, watch } from 'vue'
import type { JobQuery } from '@/features/jobs/types/jobQuery'

const filterOptions = {
  work_policy: ['remote', 'hybrid', 'onsite', 'unknown'],
  seniority: [
    'entry',
    'junior',
    'mid',
    'senior',
    'lead',
    'principal',
    'executive',
    'unknown',
  ],
  employment_type: [
    'full_time',
    'part_time',
    'contract',
    'freelance',
    'internship',
    'temporary',
  ],
}

const filterLabels = {
  work_policy: 'Work policy',
  seniority: 'Seniority',
  employment_type: 'Employment type',
}

export function useJobFilters(activeQuery: () => JobQuery, apply: (query: JobQuery) => void) {
  const filterPanel = ref<HTMLDetailsElement>()
  const draft = reactive({ ...activeQuery() })
  const initiallyExpanded = Object.entries(activeQuery())
    .some(([key, value]) => key !== 'q' && value)
  let keepDraftOnSearchClear = false
  watch(activeQuery, (query) => {
    if (keepDraftOnSearchClear) {
      keepDraftOnSearchClear = false
      return
    }
    Object.assign(draft, query)
  })
  function resetSearchOnClear(event: Event) {
    const input = event.target
    if (input instanceof HTMLInputElement && input.value === '' && activeQuery().q) {
      keepDraftOnSearchClear = true
      apply({ ...activeQuery(), q: '' })
    }
  }

  function revealInvalidFilter() {
    if (filterPanel.value) filterPanel.value.open = true
  }

  function hasSalaryFilter() {
    return Boolean(draft.salary_minimum || draft.salary_currency || draft.salary_period)
  }

  return {
    filterOptions,
    filterLabels,
    filterPanel,
    draft,
    initiallyExpanded,
    resetSearchOnClear,
    revealInvalidFilter,
    hasSalaryFilter,
  }
}
