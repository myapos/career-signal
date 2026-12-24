import { describe, expect, it } from 'vitest'
import { ref } from 'vue'
import { usePagination } from '@/shared/utils/usePagination'

describe('usePagination', () => {
  it('should paginate results and keep navigation within the available pages', () => {
    const source = ref([1, 2, 3, 4, 5, 6])
    const result = usePagination(source, 5)
    expect(result.items.value).toEqual([1, 2, 3, 4, 5])
    result.goToPage(2)
    expect(result.items.value).toEqual([6])
    expect(result.start.value).toBe(5)
    result.goToPage(9)
    expect(result.page.value).toBe(2)
    result.goToPage(0)
    expect(result.page.value).toBe(1)
  })

  it('should reset to the first page when new results arrive', () => {
    const source = ref([1, 2, 3, 4, 5, 6])
    const result = usePagination(source)
    result.goToPage(2)
    source.value = [7, 8, 9]
    expect(result.page.value).toBe(1)
    expect(result.items.value).toEqual([7, 8, 9])
  })
})
