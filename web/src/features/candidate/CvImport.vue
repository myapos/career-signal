<script setup lang="ts">
import { ListPlus, Plus, X } from '@lucide/vue'
import { useCvImport } from '@/features/candidate/utils/useCvImport'
import IconButton from '@/shared/IconButton.vue'
import SeverityIcon from '@/shared/SeverityIcon.vue'

defineProps<{ token: string }>()
const skills = defineModel<string[]>({ required: true })
const { suggestions, checked, error, busy, choose, clear, apply, applyAll } = useCvImport()
</script>

<template>
  <fieldset>
    <legend>Import skills from your CV</legend>
    <p>Choose a PDF, DOCX, or ODT with selectable text, up to 2 MiB. CareerSignal reads it locally and discards the file. Only skills you add and save become part of your saved profile.</p>
    <input type="file" accept=".pdf,.docx,.odt" aria-label="Choose a CV" @change="choose($event, token)">
    <p v-if="busy" role="status">Reading your CV…</p>
    <p v-if="error" class="import-error" role="alert">
      <SeverityIcon severity="error" />
      <span>{{ error }}</span>
    </p>
    <template v-if="suggestions">
      <p v-if="!suggestions.length" role="status">We found no skills from our catalog. You can add skills manually below.</p>
      <template v-else>
        <p>Check the skills you use. Each suggestion shows where we found it.</p>
        <label v-for="item in suggestions" :key="item.skill">
          <input v-model="checked" type="checkbox" :value="item.skill" :disabled="skills.includes(item.skill)">
          <strong>{{ item.skill }}</strong> {{ skills.includes(item.skill) ? '· Already in profile' : '' }}
          <small>Line {{ item.line }} · {{ item.excerpt }}</small>
        </label>
      </template>
    </template>
    <div v-if="busy || suggestions || error" class="import-actions">
      <template v-if="suggestions && suggestions.length">
        <IconButton :icon="Plus" label="Add selected skills" plain :disabled="!checked.length" @click="skills = apply(skills)" />
        <IconButton :icon="ListPlus" label="Add all skills" plain :disabled="suggestions.every(item => skills.includes(item.skill))" @click="skills = applyAll(skills)" />
      </template>
      <IconButton :icon="X" :label="busy ? 'Cancel' : 'Dismiss'" plain @click="clear" />
    </div>
  </fieldset>
</template>

<style scoped>
fieldset { min-inline-size: 0; margin-block: 1rem; }
input[type=file] { max-width: 100%; }
label, small { display: block; margin-block: .5rem; overflow-wrap: anywhere; }
.import-error { display: flex; align-items: flex-start; gap: .5rem; }
.import-actions { display: flex; flex-wrap: wrap; align-items: center; gap: .25rem; margin-block-start: .5rem; }
</style>
