<script setup lang="ts">
import { CircleAlert, Info, RotateCw } from '@lucide/vue'
import IconButton from '@/shared/IconButton.vue'
import DetailsDialog from '@/shared/DetailsDialog.vue'
import { useRefresh } from '@/features/refresh/utils/useRefresh'
import { date, providerName } from '@/shared/utils/display'
import type { Provider } from '@/api/types/responses'
import StatusToast from '@/shared/StatusToast.vue'

const props = defineProps<{ providers?: Provider[] }>()
const emit = defineEmits<{ finished: [] }>()
const { run, error, busy, startingFirstSync, syncNow, toast, toastSeverity, dismissToast, detailsOpen, hasIssue } = useRefresh(() => emit('finished'))
const messages = {
  running: 'Syncing providers…',
  linking: 'Updating job results…',
  completed: 'Sync finished.',
  partial: 'Sync finished with provider issues.',
  failed: 'Sync failed. Check the provider outcomes below.',
}
const providerStatuses: Record<string, string> = {
  running: 'Syncing',
  healthy: 'Synced',
  already_completed: 'Synced',
  busy: 'Already syncing',
  misconfigured: 'Setup required',
  degraded: 'Degraded',
  rate_limited: 'Rate limited',
  failed: 'Failed',
}
</script>

<template>
  <div class="refresh-controls" role="group" aria-label="Provider refresh">
    <span v-if="busy" class="refresh-message" role="status">
      {{ startingFirstSync ? 'First sync in progress…' : (run && messages[run.status]) || 'Starting sync…' }}
    </span>
    <IconButton
      :icon="RotateCw"
      label="Sync now"
      :tooltip="busy ? 'Sync in progress' : 'Sync now'"
      :class="{ syncing: busy }"
      plain
      align="end"
      @click="syncNow"
    />
    <IconButton
      v-if="run || error"
      :icon="hasIssue ? CircleAlert : Info"
      label="Sync details"
      aria-haspopup="dialog"
      :hide-tooltip="detailsOpen"
      plain
      align="end"
      @click="detailsOpen = true"
    />
    <span class="refresh-announcement" role="status">
      {{ !busy && run?.status === 'completed' ? messages.completed : '' }}
    </span>
    <DetailsDialog v-if="detailsOpen" title="Sync details" @close="detailsOpen = false">
      <p v-if="error">{{ error }}</p>
      <p v-if="run" role="status">{{ messages[run.status] }}</p>
      <ul v-if="run" class="provider-progress">
        <li v-for="(outcome, provider) in run.providers" :key="provider">
          <strong>{{ providerName(provider, props.providers) }}</strong>
          <span>
            {{ providerStatuses[outcome.status] ?? 'Unavailable' }}
            <template v-if="['healthy', 'already_completed'].includes(outcome.status)">
              · {{ outcome.observations.toLocaleString() }} observations
            </template>
            <template v-if="outcome.retry_at"> · Retry after {{ date(outcome.retry_at) }}</template>
          </span>
        </li>
      </ul>
    </DetailsDialog>
  </div>
  <StatusToast :message="toast" :severity="toastSeverity" @dismiss="dismissToast" />
</template>

<style scoped>
.refresh-controls {
  display: inline-flex;
  align-items: center;
  gap: .5rem;
  position: relative;
  margin-inline-start: auto;
}
.refresh-message { color: var(--muted); font-size: .9rem; }
.syncing :deep(button) { cursor: progress; color: var(--muted); }
@media (max-width: 30rem) {
  .refresh-controls {
    display: grid;
    grid-template-columns: repeat(2, auto);
  }
  .refresh-message {
    grid-column: 1 / -1;
    grid-row: 2;
    inline-size: 0;
    min-inline-size: 100%;
    text-align: end;
  }
}
@media (prefers-reduced-motion: no-preference) {
  .syncing :deep(svg) { animation: refresh-spin 1.5s linear infinite; }
}
@keyframes refresh-spin { to { transform: rotate(360deg); } }
.refresh-announcement {
  position: absolute;
  inline-size: 1px;
  block-size: 1px;
  overflow: hidden;
  clip-path: inset(50%);
}
.provider-progress {
  display: grid;
  gap: .5rem;
  padding: 0;
  margin: 0;
  list-style: none;
  font-size: .9rem;
}
.provider-progress li { display: grid; }
.provider-progress span { color: var(--muted); }
</style>
