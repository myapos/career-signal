import { describe, expect, it } from 'vitest'
import { ref } from 'vue'
import { useListSearch } from '@/shared/utils/useListSearch'

describe('useListSearch', () => {
  it('should match partial text without regard to case and restore results when cleared', () => {
    const entries = ref([{ name: 'Data Engineer' }, { name: 'Frontend Engineer' }])
    const search = useListSearch(entries, (entry) => entry.name)
    search.query.value = ' DATA '
    expect(search.filtered.value).toEqual([{ name: 'Data Engineer' }])
    search.query.value = 'missing'
    expect(search.filtered.value).toEqual([])
    search.query.value = ''
    expect(search.filtered.value).toEqual(entries.value)
  })
})
