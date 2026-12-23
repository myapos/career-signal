<script setup lang="ts">
import { X } from '@lucide/vue'
import { onMounted, ref, useId } from 'vue'
import IconButton from '@/shared/IconButton.vue'
import { useDialogBackdrop } from '@/shared/utils/useDialogBackdrop'

defineProps<{ title: string }>()
const emit = defineEmits<{ close: [] }>()
const headingId = useId()
const dialog = ref<HTMLDialogElement>()
const { rememberBackdrop, forgetBackdrop, closeFromBackdrop } = useDialogBackdrop(dialog)
onMounted(() => dialog.value?.showModal())
</script>

<template>
  <dialog
    ref="dialog"
    class="detail"
    :aria-labelledby="headingId"
    @pointerdown="rememberBackdrop"
    @pointercancel="forgetBackdrop"
    @click="closeFromBackdrop"
    @close="emit('close')"
  >
    <header class="detail-header">
      <h2 :id="headingId">{{ title }}</h2>
      <IconButton
        :icon="X"
        label="Close details"
        hide-tooltip
        plain
        class="detail-close"
        autofocus
        @click="dialog?.close()"
      />
    </header>
    <slot />
  </dialog>
</template>

<style scoped>
.detail {
  box-sizing: border-box;
  width: min(38rem, calc(100% - 2rem));
  max-height: calc(100dvh - 2rem);
  margin: auto;
  overflow-wrap: anywhere;
  color: var(--text);
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 0.65rem;
}
.detail::backdrop {
  background: rgb(0 0 0 / 55%);
}
.detail-header {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  justify-content: space-between;
  gap: 0.5rem 1rem;
  margin-bottom: 1rem;
}
.detail-header h2 {
  margin: 0;
}
</style>
