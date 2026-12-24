import { computed, ref, watch, type MaybeRefOrGetter, toValue } from 'vue'

export function usePagination<T>(source: MaybeRefOrGetter<readonly T[]>, pageSize = 5) {
  const page = ref(1)
  const total = computed(() => toValue(source).length)
  const pages = computed(() => Math.max(1, Math.ceil(total.value / pageSize)))
  const start = computed(() => (page.value - 1) * pageSize)
  const items = computed(() => toValue(source).slice(start.value, start.value + pageSize))

  watch(() => toValue(source), () => { page.value = 1 }, { flush: 'sync' })

  function goToPage(value: number) {
    page.value = Math.max(1, Math.min(pages.value, value))
  }

  return { page, pages, total, start, items, goToPage }
}
