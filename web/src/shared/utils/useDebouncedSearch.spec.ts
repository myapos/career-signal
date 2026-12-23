import { effectScope, ref } from 'vue'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { searchDebounceMs, useDebouncedSearch } from '@/shared/utils/useDebouncedSearch'

describe('debounced search', () => {
  beforeEach(() => vi.useFakeTimers())
  afterEach(() => vi.useRealTimers())

  it('should wait for typing to pause and apply only the latest query', () => {
    const scope = effectScope()
    const query = ref('')
    const { appliedQuery } = scope.run(() => useDebouncedSearch(query))!
    query.value = 'fr'
    vi.advanceTimersByTime(searchDebounceMs - 1)
    query.value = 'frontend'
    vi.advanceTimersByTime(searchDebounceMs - 1)
    expect(appliedQuery.value).toBe('')
    vi.advanceTimersByTime(1)
    expect(appliedQuery.value).toBe('frontend')
    scope.stop()
  })

  it('should apply explicit actions immediately and cancel work on disposal', () => {
    const scope = effectScope()
    const query = ref('')
    const { appliedQuery, flush } = scope.run(() => useDebouncedSearch(query))!
    query.value = 'python'
    flush()
    expect(appliedQuery.value).toBe('python')
    query.value = 'java'
    query.value = ''
    expect(appliedQuery.value).toBe('')
    query.value = 'sql'
    scope.stop()
    vi.runOnlyPendingTimers()
    expect(appliedQuery.value).toBe('')
  })
})
