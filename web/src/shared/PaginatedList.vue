<script setup lang="ts" generic="T">
import { usePagination } from '@/shared/utils/usePagination'
import IconButton from '@/shared/IconButton.vue'
import { ChevronLeft, ChevronRight } from '@lucide/vue'
import ClearableInput from '@/shared/ClearableInput.vue'
import { useListSearch } from '@/shared/utils/useListSearch'

const props = defineProps<{ items: readonly T[]; label: string; searchBy?: (item: T) => string }>()
const { query, filtered } = useListSearch(() => props.items, (item) => props.searchBy?.(item) ?? '')
const { page, pages, total, start, items: pageItems, goToPage } = usePagination(filtered)
</script>

<template>
  <label v-if="searchBy" class="list-search">
    Search {{ label.toLocaleLowerCase() }}
    <ClearableInput v-model="query" type="search" :clear-label="`Clear ${label.toLocaleLowerCase()} search`" />
  </label>
  <p v-if="searchBy && !total" role="status">No results match your search.</p>
  <slot v-else :items="pageItems" :start="start" />
  <nav v-if="pages > 1" class="pagination" :aria-label="`${label} pagination`">
    <IconButton :icon="ChevronLeft" label="Previous page" plain :disabled="page === 1" @click="goToPage(page - 1)" />
    <span aria-live="polite">Page {{ page }} of {{ pages }} · {{ total }} total</span>
    <IconButton :icon="ChevronRight" label="Next page" plain :disabled="page === pages" @click="goToPage(page + 1)" />
  </nav>
</template>

<style scoped>
.pagination { display: flex; align-items: center; flex-wrap: wrap; gap: .75rem; margin-block: 1rem; }
.list-search { display: block; max-width: 24rem; margin-block: .75rem; }
</style>
