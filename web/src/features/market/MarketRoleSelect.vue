<script setup lang="ts">
import { useMarketRoleSelect } from "@/features/market/utils/useMarketRoleSelect";
import { ChevronDown, X } from "@lucide/vue";
import { useId, useTemplateRef } from "vue";
import IconButton from "@/shared/IconButton.vue";
import type { SkillRelationships } from "@/api/types/responses";

const props = defineProps<{
  roles: SkillRelationships["roles"];
  selected?: SkillRelationships["roles"][number];
  label?: string;
  clearLabel?: string;
  emptyMessage?: string;
}>();
const emit = defineEmits<{ select: [value: string] }>();
const id = useId();
const listId = `${id}-roles`;
const input = useTemplateRef<HTMLInputElement>("input");
const {
  open,
  query,
  active,
  matches,
  openList,
  updateQuery,
  closeList,
  closeOnFocusOut,
  clearSearch,
  selectRole,
  moveActive,
  acceptActive,
} = useMarketRoleSelect(
  () => props.roles,
  (value) => emit("select", value),
  input,
  listId,
);
</script>

<template>
  <div class="role-select">
    <label :for="id">{{ label ?? 'Role group' }}</label>
    <div class="control" @focusout="closeOnFocusOut">
      <input
        :id="id"
        ref="input"
        role="combobox"
        type="text"
        autocomplete="off"
        aria-autocomplete="list"
        :aria-expanded="open"
        :aria-controls="open ? listId : undefined"
        :aria-activedescendant="
          open && active >= 0 ? `${listId}-${active}` : undefined
        "
        :value="query ?? selected?.label ?? ''"
        @focus="openList"
        @click="openList"
        @input="updateQuery"
        @keydown.down="moveActive($event, 1)"
        @keydown.up="moveActive($event, -1)"
        @keydown.enter="acceptActive"
        @keydown.esc="closeList"
      />
      <div v-if="(query ?? selected?.label ?? '') !== ''" class="clear-role">
        <IconButton
          :icon="X"
          :label="clearLabel ?? 'Clear role search'"
          align="end"
          plain
          @click="clearSearch"
        />
      </div>
      <ChevronDown :size="16" class="chevron" aria-hidden="true" />
      <div v-if="open" class="popup">
        <p v-if="!matches.length" role="status">
          {{ emptyMessage ?? 'No role groups match your search.' }}
        </p>
        <ul :id="listId" role="listbox" aria-label="Role groups">
          <li
            v-for="(match, index) in matches"
            :id="`${listId}-${index}`"
            :key="match.value"
            role="option"
            :aria-selected="match.value === selected?.value"
            :class="{ active: index === active }"
            @mousedown.prevent
            @click="selectRole(match.value)"
          >
            {{ match.label }}
          </li>
        </ul>
      </div>
    </div>
  </div>
</template>

<style scoped>
.role-select {
  margin-block-end: 0.65rem;
}
.control {
  position: relative;
}
input {
  width: 100%;
  padding-inline-end: 4rem;
}
.clear-role {
  position: absolute;
  inset-inline-end: 1.8rem;
  top: 50%;
  transform: translateY(-50%);
}
.clear-role :deep(.icon-button) {
  min-inline-size: 32px;
  min-block-size: 32px;
  padding: 0;
  border-color: transparent;
}
.clear-role :deep(.icon-button:enabled:hover) {
  box-shadow: none;
}
.chevron {
  position: absolute;
  inset-inline-end: 0.65rem;
  top: 50%;
  transform: translateY(-50%);
  pointer-events: none;
}
.popup {
  position: absolute;
  z-index: 2;
  inset-inline: 0;
  top: 100%;
  margin-block-start: 0.2rem;
  background: var(--surface);
  border: 1px solid var(--control-border);
  border-radius: 0.3rem;
}
ul {
  max-block-size: 15rem;
  overflow: auto;
  list-style: none;
  margin: 0;
  padding: 0;
}
li,
p {
  padding: 0.45rem 0.7rem;
  margin: 0;
}
li {
  cursor: pointer;
}
li.active,
li:hover {
  background: var(--disabled);
}
</style>
