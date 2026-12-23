import { getCurrentScope, onScopeDispose, shallowRef, watch, type Ref } from 'vue'

export const searchDebounceMs = 500

export function useDebouncedSearch(query: Readonly<Ref<string | null>>) {
  const appliedQuery = shallowRef(query.value)
  let timer: ReturnType<typeof setTimeout> | undefined

  function flush() {
    clearTimeout(timer)
    timer = undefined
    appliedQuery.value = query.value
  }

  watch(query, (value) => {
    clearTimeout(timer)
    if (!value) {
      flush()
      return
    }
    timer = setTimeout(flush, searchDebounceMs)
  }, { flush: 'sync' })

  if (getCurrentScope()) onScopeDispose(() => clearTimeout(timer))
  return { appliedQuery, flush }
}
