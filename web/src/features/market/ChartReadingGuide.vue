<script setup lang="ts">
import { Info } from '@lucide/vue'
</script>

<template>
  <details class="reading-guide disclosure-reveal">
    <summary><Info :size="16" aria-hidden="true" /> How to read this chart</summary>
    <div><slot /></div>
  </details>
</template>

<style scoped>
.reading-guide {
  margin-block: .75rem;
  padding: .65rem .8rem;
  border: 1px solid var(--border);
  border-radius: .4rem;
  background: var(--background);
}
summary { cursor: pointer; font-weight: 600; }
summary svg { vertical-align: text-bottom; margin-inline-end: .25rem; }
.reading-guide :deep(p) { margin-block: .5rem 0; }
</style>
