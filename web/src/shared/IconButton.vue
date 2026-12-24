<script setup lang="ts">
import { useTooltipControl } from '@/shared/utils/useTooltipControl'
import type { Component } from 'vue'
import { ref } from 'vue'

defineOptions({ inheritAttrs: false })
const props = withDefaults(defineProps<{
  icon: Component
  label: string
  tooltip?: string
  hideTooltip?: boolean
  align?: 'start' | 'end'
  type?: 'button' | 'submit'
  plain?: boolean
  tapTooltip?: boolean
}>(), { align: 'start', type: 'button' })

const control = ref<HTMLElement>()
const { tooltipOpen, dismissed, toggleTooltip, dismissTooltip, closeOnBlur } =
  useTooltipControl(() => props, control)
</script>

<template>
  <span ref="control" class="icon-control" @mouseleave="dismissed = false">
    <button
      v-bind="$attrs"
      class="icon-button"
      :class="{ plain }"
      :type="type"
      :aria-label="label"
      @focus="dismissed = false"
      @blur="closeOnBlur"
      @click="toggleTooltip"
      @keydown.esc="dismissTooltip"
    >
      <component :is="icon" :size="18" aria-hidden="true" focusable="false" />
      <slot />
    </button>
    <span v-if="!hideTooltip && !dismissed" class="tooltip" :class="{ 'tooltip-end': align === 'end', 'tooltip-open': tooltipOpen }" aria-hidden="true">
      <span>{{ tooltip ?? label }}</span>
    </span>
  </span>
</template>

<style scoped>
.icon-control {
  display: inline-flex;
  position: relative;
  vertical-align: middle;
  max-inline-size: 100%;
}
.icon-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: .45rem;
  min-inline-size: 44px;
  min-block-size: 44px;
  padding: .45rem .65rem;
}
.icon-button.plain {
  border: none;
  color: var(--accent);
  background: transparent;
}
.icon-button.delete-action { color: var(--error-icon); }
.icon-button.job-link {
  justify-content: flex-start;
  align-items: baseline;
  padding: 0;
  min-block-size: 0;
  overflow-wrap: anywhere;
}
.icon-button.job-link :deep(svg) {
  align-self: center;
}
.icon-button:not(:disabled, .job-link, .plain):hover {
  box-shadow: inset 0 0 0 1px currentColor;
}
.icon-button :deep(svg) {
  flex: none;
}
.tooltip {
  display: none;
  position: absolute;
  z-index: 2;
  inset-block-start: 100%;
  inset-inline-start: 0;
  inline-size: max-content;
  max-inline-size: 12rem;
  padding-block-start: .25rem;
  font-size: .85rem;
  font-weight: 400;
  line-height: 1.3;
}
.tooltip-end {
  inset-inline: auto 0;
}
.tooltip > span {
  display: block;
  padding: .35rem .55rem;
  color: var(--surface);
  background: var(--text);
  border-radius: .3rem;
}
.tooltip.tooltip-open,
.icon-control:has(.icon-button:focus-visible) > .tooltip {
  display: block;
}
@media (hover: hover) {
  .icon-control:hover > .tooltip {
    display: block;
  }
}
</style>
