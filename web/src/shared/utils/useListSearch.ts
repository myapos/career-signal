import { computed, ref, toValue, type MaybeRefOrGetter } from 'vue'

export function useListSearch<T>(
  source: MaybeRefOrGetter<readonly T[]>,
  searchText: (item: T) => string,
) {
  const query = ref('')
  const filtered = computed(() => {
    const term = query.value.trim().toLocaleLowerCase()
    return term
      ? toValue(source).filter((item) => searchText(item).toLocaleLowerCase().includes(term))
      : toValue(source)
  })
  return { query, filtered }
}
