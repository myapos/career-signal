<script setup lang="ts">
import { X } from '@lucide/vue'
import IconButton from '@/shared/IconButton.vue'
import SeverityIcon from '@/shared/SeverityIcon.vue'

defineProps<{ message: string; severity: 'info' | 'warning' | 'error' }>()

defineEmits<{ dismiss: [] }>()
</script>

<template>
  <Teleport to="body">
    <div class="toast" :class="{ 'toast-visible': message }">
      <p role="status" aria-atomic="true">
        <SeverityIcon v-if="message" :severity="severity" />
        <span>{{ message }}</span>
      </p>
      <IconButton
        v-if="message"
        :icon="X"
        label="Dismiss notification"
        align="end"
        plain
        @click="$emit('dismiss')"
      />
    </div>
  </Teleport>
</template>

<style scoped>
.toast {
  position: fixed;
  z-index: 5;
  inset-block-start: 1rem;
  inset-inline-end: 1rem;
  display: flex;
  align-items: center;
  gap: .5rem;
  max-inline-size: min(25rem, calc(100% - 2rem));
  pointer-events: none;
}
.toast-visible {
  padding: .5rem .65rem .5rem .9rem;
  border: 1px solid var(--control-border);
  border-radius: .65rem;
  background: var(--surface);
  color: var(--text);
  box-shadow: 0 .25rem 1rem rgb(0 0 0 / 18%);
  pointer-events: auto;
}
.toast p {
  display: flex;
  align-items: center;
  gap: .5rem;
  margin: 0;
}
</style>
