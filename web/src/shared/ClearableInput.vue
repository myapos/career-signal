<script setup lang="ts">
import { useClearableInput } from '@/shared/utils/useClearableInput'
import { X } from '@lucide/vue'
import { useTemplateRef } from 'vue'
import IconButton from '@/shared/IconButton.vue'

defineOptions({ inheritAttrs: false })
defineProps<{ clearLabel: string; disabled?: boolean; readonly?: boolean }>()
const value = defineModel<string>({ required: true })
const input = useTemplateRef<HTMLInputElement>('input')
const { clearedWithPointer, clear } = useClearableInput(value, input)
</script>

<template>
  <div class="clearable-input">
    <input
      v-bind="$attrs"
      ref="input"
      v-model="value"
      :disabled="disabled"
      :readonly="readonly"
      :class="{
        'has-clear': value !== '' && !disabled && !readonly,
        'cleared-with-pointer': clearedWithPointer,
      }"
      @blur="clearedWithPointer = false"
      @keydown="clearedWithPointer = false"
    >
    <div v-if="value !== '' && !disabled && !readonly" class="clear-button">
      <IconButton :icon="X" :label="clearLabel" align="end" plain @click="clear" />
    </div>
  </div>
</template>

<style scoped>
.clearable-input { position: relative; min-width: 0; }
input { display: block; width: 100%; }
input.has-clear { padding-inline-end: 2.75rem; }
input.cleared-with-pointer:focus-visible { border-color: var(--control-border); }
input[type="search"]::-webkit-search-cancel-button { appearance: none; }
.clear-button {
  position: absolute;
  inset-block: 0;
  inset-inline-end: .25rem;
  display: flex;
  align-items: center;
}
.clear-button :deep(.icon-button) {
  min-inline-size: 32px;
  min-block-size: 32px;
  padding: 0;
  border-color: transparent;
  cursor: pointer;
}
.clear-button :deep(.icon-button:hover) { box-shadow: none; }
.clear-button :deep(.icon-button:focus-visible) {
  outline: none;
  background: var(--disabled);
}
</style>
