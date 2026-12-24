<script setup lang="ts" generic="T extends string | { value: string; label: string }">
import { Check, ChevronDown, Plus, Trash2, X } from '@lucide/vue'
import { useId, watch } from 'vue'
import IconButton from '@/shared/IconButton.vue'
import { useChipSelect } from '@/shared/utils/useChipSelect'

const props = defineProps<{
  title: string
  placeholder: string
  options: T[]
  selected: T[]
  limit?: number
  loading?: boolean
  help?: string
  clearLabel: string
  clearAllLabel?: string
}>()
const query = defineModel<string>({ required: true })
const emit = defineEmits<{ select: [item: T]; remove: [item: T]; clearAll: []; open: []; close: [] }>()
const id = useId()
const listId = `${id}-options`
const {
  input, open, active, invalid, label, keyOf, chosen, full,
  show, close, leave, search, choose, move, accept,
} = useChipSelect<T>(props, query, (item) => emit('select', item), listId)
watch(open, (visible) => {
  if (visible) emit('open')
  else emit('close')
})
</script>

<template>
  <div @focusout="leave">
    <div class="select-heading">
      <label :for="id">{{ title }}</label>
      <IconButton
        v-if="clearAllLabel && selected.length >= 3"
        class="delete-action"
        :icon="Trash2"
        :label="clearAllLabel"
        align="end"
        plain
        @click="close(); emit('clearAll')"
      />
    </div>
    <div class="chip-control" @click.self="show">
      <ul v-if="selected.length" class="selected-tags" :aria-label="title + ' selections'">
        <li v-for="item in selected" :key="keyOf(item)">
          <span class="selection-chip">
            {{ label(item) }}
            <IconButton
              :icon="X"
              :label="`Remove ${label(item)}`"
              hide-tooltip
              plain
              @click="emit('remove', item)"
            />
          </span>
        </li>
      </ul>
      <input
        :id="id"
        ref="input"
        role="combobox"
        type="text"
        autocomplete="off"
        aria-autocomplete="list"
        :aria-describedby="help ? id + '-help' : undefined"
        :aria-expanded="open"
        :aria-controls="open && options.length && !loading ? listId : undefined"
        :aria-activedescendant="open && active >= 0 ? `${listId}-${active}` : undefined"
        :value="query"
        :placeholder="selected.length ? '' : placeholder"
        @focus="show()"
        @click="show()"
        @input="search(($event.target as HTMLInputElement).value)"
        @keydown.down.prevent="move(1)"
        @keydown.up.prevent="move(-1)"
        @keydown.enter="accept"
        @keydown.esc="close"
      >
      <div v-if="query" class="clear-search">
        <IconButton :icon="X" :label="clearLabel" hide-tooltip plain @mousedown.prevent @click="search(''); show()" />
      </div>
      <ChevronDown class="search-chevron" :size="16" aria-hidden="true" />
      <div v-if="open" class="options-panel">
        <slot v-if="loading || !options.length" name="status" />
        <ul v-else :id="listId" class="options" role="listbox" :aria-label="title" aria-multiselectable="true">
          <li
            v-for="(item, index) in options"
            :id="`${listId}-${index}`"
            :key="keyOf(item)"
            role="option"
            :aria-selected="chosen.has(keyOf(item))"
            :aria-disabled="full && !chosen.has(keyOf(item))"
            :class="{ active: index === active }"
            @mousedown.prevent
            @mousemove="active = index"
            @click="choose(item)"
          >
            <span><slot :item="item">{{ label(item) }}</slot></span>
            <component :is="chosen.has(keyOf(item)) ? Check : Plus" :size="18" aria-hidden="true" />
          </li>
        </ul>
      </div>
    </div>
    <small v-if="help" :id="id + '-help'">{{ help }}</small>
    <p v-if="invalid" role="alert">Choose an option from the suggestions.</p>
  </div>
</template>

<style scoped>
.select-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: .5rem;
}
.select-heading :deep(.icon-button) { border: 0; }
.select-heading :deep(.icon-button:enabled:hover) { box-shadow: none; }
.chip-control {
  position: relative;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: .4rem;
  padding-block: .55rem;
  padding-inline: .65rem 4rem;
  background: var(--surface);
  border: 1px solid var(--control-border);
  border-radius: .3rem;
}
.chip-control:focus-within { border-color: var(--focus); }
.chip-control input {
  flex: 1 1 8rem;
  padding: .3rem;
  border: 0;
}
.selected-tags {
  display: contents;
  margin: 0;
}
.clear-search {
  position: absolute;
  inset-inline-end: 1.8rem;
  inset-block-start: 50%;
  transform: translateY(-50%);
}
.clear-search :deep(.icon-button) {
  min-inline-size: 32px;
  min-block-size: 32px;
  padding: 0;
  border-color: transparent;
}
.clear-search :deep(.icon-button:enabled:hover) { box-shadow: none; }
.search-chevron {
  position: absolute;
  inset-inline-end: .65rem;
  inset-block-start: 50%;
  transform: translateY(-50%);
  pointer-events: none;
}
.options-panel {
  position: absolute;
  z-index: 3;
  inset-inline: 0;
  inset-block-start: 100%;
  margin-block-start: .2rem;
  background: var(--surface);
  border: 1px solid var(--control-border);
  border-radius: .3rem;
}
.options-panel > :deep(p) { padding: .45rem .7rem; margin: 0; }
.options, .selected-tags {
  padding: 0;
  list-style: none;
}
.options {
  max-block-size: 15rem;
  overflow: auto;
  margin: 0;
}
.options li {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: .5rem 1rem;
  padding: .45rem .7rem;
  cursor: pointer;
}
.options li.active, .options li:hover {
  background: var(--disabled);
}
.options li[aria-disabled="true"] { opacity: .6; }
.options li svg { flex: none; }
.selected-tags li { max-inline-size: 100%; }
.selection-chip {
  display: inline-flex;
  max-inline-size: 100%;
  overflow-wrap: anywhere;
  background: var(--disabled);
  align-items: center;
  gap: .2rem;
  padding-inline-start: .55rem;
  border: 1px solid currentColor;
  border-radius: 999px;
}
.selected-tags :deep(.icon-button) {
  min-inline-size: 2rem;
  min-block-size: 2rem;
  padding: .2rem;
  border: 0;
  color: inherit;
  background: transparent;
}
.selected-tags :deep(.icon-button:hover) { box-shadow: none; }
</style>
