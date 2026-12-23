<script setup lang="ts">
import { CircleX, Info, TriangleAlert } from '@lucide/vue'

defineProps<{ severity: 'info' | 'warning' | 'error' }>()

const icons = { info: Info, warning: TriangleAlert, error: CircleX }
const labels = { info: 'Information', warning: 'Warning', error: 'Error' }
</script>

<template>
  <span class="severity-icon" :class="severity">
    <component :is="icons[severity]" :size="20" aria-hidden="true" focusable="false" />
    <span class="severity-label">{{ labels[severity] }}. </span>
  </span>
</template>

<style scoped>
.severity-icon { display: inline-flex; flex: none; }
.severity-icon.info { color: var(--accent); }
.severity-icon.warning { color: var(--focus); }
.severity-icon.error { color: var(--error-icon); }
.severity-label {
  position: absolute;
  inline-size: 1px;
  block-size: 1px;
  overflow: hidden;
  clip-path: inset(50%);
}
</style>
