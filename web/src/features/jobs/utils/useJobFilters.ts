import { reactive, ref, watch } from 'vue'
import { useDebouncedSearch } from '@/shared/utils/useDebouncedSearch'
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
  const searchInput = ref<string | null>(null)
  const { appliedQuery, flush } = useDebouncedSearch(searchInput)
  let keepFilterDraft = false

  watch(activeQuery, (query) => {
    if (keepFilterDraft) {
      keepFilterDraft = false
      return
    }
    searchInput.value = null
    Object.assign(draft, query)
  })

  function applySearch(value: string) {
    const active = activeQuery()
    if (value === active.q) return
    keepFilterDraft = true
    apply({ ...active, q: value })
  }

  watch(appliedQuery, (value) => {
    if (value) applySearch(value)
  }, { flush: 'sync' })

  function updateSearch(value: string) {
    searchInput.value = value.trim()
    // Clearing must also reset a search that was active when the form opened.
    if (!searchInput.value) applySearch('')
  }

  function submitFilters() {
    searchInput.value = null
    flush()
    keepFilterDraft = false
    apply({ ...draft })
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
    updateSearch,
    submitFilters,
    revealInvalidFilter,
    hasSalaryFilter,
  }
}
