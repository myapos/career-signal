<script setup lang="ts">
import { BookmarkCheck, BookmarkPlus, RotateCw } from '@lucide/vue'
import IconButton from '@/shared/IconButton.vue'
import DetailsDialog from '@/shared/DetailsDialog.vue'
import type { Provider } from '@/api/types/responses'
import { useJobEvidence } from '@/features/jobs/utils/useJobEvidence'
import { date, listingText, providerName, safeLink } from '@/shared/utils/display'
import { companyWatchlist } from '@/features/watchlist/utils/companyWatchlist'

const { isSaved, setSaved, storageError } = companyWatchlist
const props = defineProps<{ jobId: string; providers?: Provider[] }>()
const emit = defineEmits<{ close: [] }>()
const { detail, failed, sourceGroups, loadDetail } = useJobEvidence(() => props.jobId)
</script>

<template>
  <DetailsDialog title="Job details" @close="emit('close')">
    <p v-if="failed" role="alert">Source evidence could not be loaded. <IconButton :icon="RotateCw" label="Retry job details" @click="loadDetail" /></p>
    <template v-else-if="detail">
      <h3>{{ listingText(detail.job.title) }} · {{ detail.job.company ? listingText(detail.job.company) : 'Company unavailable' }}</h3>
      <p v-if="detail.current_display?.eligibility_text">
        Eligible locations: {{ listingText(detail.current_display.eligibility_text) }}
        · {{ providerName(detail.current_display.display_provider_id, providers) }}
      </p>
      <p v-if="detail.job.company?.trim()">
        <IconButton
          :icon="isSaved(detail.job.company) ? BookmarkCheck : BookmarkPlus"
          label="Save company to watchlist"
          :tooltip="isSaved(detail.job.company) ? 'Remove company from watchlist' : 'Save company to watchlist'"
          :aria-pressed="isSaved(detail.job.company)"
          @click="setSaved(detail.job.company, !isSaved(detail.job.company))"
        />
      </p>
      <p v-if="storageError" role="alert">{{ storageError }}</p>
      <p v-if="!sourceGroups.length">No source listings are available.</p>
      <ul v-else class="source-list">
        <li v-for="{ latest, history } in sourceGroups" :key="latest.id">
          <a
            v-if="safeLink(latest.source_url)"
            :href="safeLink(latest.source_url)"
            target="_blank"
            rel="noopener"
            :aria-label="`View on ${providerName(latest.provider_id, providers)} (opens in a new tab)`"
          >
            View on {{ providerName(latest.provider_id, providers) }}
          </a>
          <span v-else>{{ providerName(latest.provider_id, providers) }}</span>
          <span class="source-date">Last observed {{ date(latest.observed_at) }}</span>
          <details v-if="history.length">
            <summary>Show history ({{ history.length }})</summary>
            <ul>
              <li v-for="source in history" :key="source.id">
                <a
                  v-if="source.source_url !== latest.source_url && safeLink(source.source_url)"
                  :href="safeLink(source.source_url)"
                  target="_blank"
                  rel="noopener"
                  :aria-label="`${date(source.observed_at)} · ${providerName(source.provider_id, providers)} (opens in a new tab)`"
                >
                  {{ date(source.observed_at) }}
                </a>
                <span v-else>{{ date(source.observed_at) }}</span>
              </li>
            </ul>
          </details>
        </li>
      </ul>
    </template>
    <p v-else role="status">Loading source evidence…</p>
  </DetailsDialog>
</template>

<style scoped>
.source-list { padding: 0; list-style: none; }
.source-list > li + li {
  border-top: 1px solid var(--border);
  margin-top: .6rem;
  padding-top: .6rem;
}
.source-date { display: block; color: var(--muted); font-size: .9rem; }
.source-list summary { cursor: pointer; }
</style>
