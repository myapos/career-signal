<script setup lang="ts">
import { useTheme } from '@/features/theme/utils/useTheme'

const { theme, toggle } = useTheme()
</script>

<template>
  <label class="theme-toggle">
    <input
      type="checkbox"
      role="switch"
      :checked="theme === 'dark'"
      @change="toggle"
    >
    <span class="theme-track" aria-hidden="true"></span>
    <span>Dark mode</span>
  </label>
</template>

<style scoped>
.theme-toggle {
  position: relative;
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  min-height: 44px;
  margin-inline-start: auto;
  cursor: pointer;
}
.theme-toggle input {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  margin: 0;
  opacity: 0;
  cursor: pointer;
}
.theme-track {
  position: relative;
  width: 2.5rem;
  height: 1.4rem;
  border: 1px solid var(--header-muted);
  border-radius: 1rem;
}
.theme-track::after {
  position: absolute;
  inset-block-start: 0.2rem;
  inset-inline-start: 0.2rem;
  width: 0.875rem;
  height: 0.875rem;
  border-radius: 50%;
  background: var(--header-muted);
  content: "";
}
.theme-toggle input:checked + .theme-track {
  background: var(--header-muted);
}
.theme-toggle input:checked + .theme-track::after {
  inset-inline-start: 1.35rem;
  background: var(--header);
}
.theme-toggle input:focus-visible + .theme-track {
  border-color: var(--focus);
  box-shadow: inset 0 0 0 1px var(--focus);
}

.theme-toggle span { color: var(--header-muted); }
</style>
