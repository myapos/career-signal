<script setup lang="ts">
import type { Summary } from '@/api/types/responses'

defineProps<{ summary: Summary }>()
</script>

<template>
  <section class="market-snapshot" aria-label="Market snapshot">
    <strong>{{ summary.current_totals.canonical_jobs.toLocaleString() }}</strong>
    <span>current jobs</span>
    <a href="/market">Market breakdowns</a>
  </section>
</template>

<style scoped>
.market-snapshot {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: .35rem .7rem;
}

.market-snapshot { margin-bottom: 1rem; }
.market-snapshot strong { font-size: 1.25rem; }
.market-snapshot a { margin-inline-start: .4rem; }
</style>
