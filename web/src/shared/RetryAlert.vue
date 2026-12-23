<script setup lang="ts">
import { RotateCw } from '@lucide/vue'
import IconButton from '@/shared/IconButton.vue'
import SeverityIcon from '@/shared/SeverityIcon.vue'

defineProps<{ severity: 'warning' | 'error'; retryLabel: string }>()
defineEmits<{ retry: [] }>()
</script>

<template>
  <div class="retry-alert">
    <p role="alert">
      <SeverityIcon :severity="severity" />
      <span><slot /></span>
    </p>
    <IconButton :icon="RotateCw" :label="retryLabel" @click="$emit('retry')" />
  </div>
</template>

<style scoped>
.retry-alert {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: .5rem;
  margin-block-end: .65rem;
}
.retry-alert p {
  display: flex;
  align-items: flex-start;
  gap: .5rem;
  min-inline-size: 0;
  margin: 0;
}
.retry-alert p > :first-child { margin-block-start: .125rem; }
</style>
