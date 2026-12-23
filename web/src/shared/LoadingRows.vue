<script setup lang="ts">
defineProps<{ label: string }>()
</script>

<template>
  <div role="status">
    <p>{{ label }}</p>
    <div v-for="row in 4" :key="row" class="placeholder-row" aria-hidden="true">
      <span></span>
      <span></span>
    </div>
  </div>
</template>

<style scoped>
.placeholder-row {
  display: grid;
  gap: .5rem;
  padding-block: .75rem;
  border-top: 1px solid var(--border);
}
.placeholder-row span {
  block-size: .8rem;
  inline-size: 55%;
  border-radius: .25rem;
  background: var(--border);
}
.placeholder-row span + span { inline-size: 30%; }
</style>
