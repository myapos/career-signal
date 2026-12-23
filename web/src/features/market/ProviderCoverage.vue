<script setup lang="ts">
import type { Provider, Summary } from '@/api/types/responses'
import { reasonLabel } from '@/features/market/utils/providerReason'
import { date, safeLink } from '@/shared/utils/display'

defineProps<{ providers?: Provider[]; summary?: Summary; marketError?: string }>()
</script>

<template>
  <aside class="panel" aria-labelledby="provider-heading">
    <h2 id="provider-heading">Provider coverage</h2>
    <p>Counts are source observations. A job may appear on several providers. Excluded providers contribute zero observations.</p>
    <p v-if="summary" class="coverage-detail">
      Unlinked observations: {{ summary.current_totals.unlinked_observations.toLocaleString() }}
    </p>
    <p v-if="!providers && !marketError" role="status">Loading providers…</p>
    <article v-for="provider in providers" :key="provider.provider" class="provider">
      <h3>
        <a
          v-if="safeLink(provider.provider_url)"
          :href="safeLink(provider.provider_url)"
          target="_blank"
          rel="noopener"
          :aria-label="`${provider.attribution} (opens in a new tab)`"
        >{{ provider.attribution }}</a>
        <span v-else>{{ provider.attribution }}</span>
      </h3>
      <p class="status">{{ provider.status.replaceAll('_', ' ') }}</p>
      <dl>
        <div><dt>Current observations</dt><dd>{{ provider.current_observations }}</dd></div>
        <div><dt>Last successful sync</dt><dd>{{ date(provider.last_success_at) }}</dd></div>
        <div v-if="provider.reason"><dt>Last sync issue</dt><dd>{{ reasonLabel(provider.reason) }}</dd></div>
        <div v-if="provider.retry_at"><dt>Retry allowed from</dt><dd>{{ date(provider.retry_at) }}</dd></div>
        <template v-for="source in summary?.current_source_coverage.filter((source) => source.provider_id === provider.provider)" :key="source.provider_id">
          <div><dt>Latest observation</dt><dd>{{ date(source.latest_observation) }}</dd></div>
          <div><dt>Missing location</dt><dd>{{ source.missing_location }} / {{ source.observations }}</dd></div>
          <div v-if="source.missing_eligibility !== undefined"><dt>Missing eligibility</dt><dd>{{ source.missing_eligibility }} / {{ source.observations }}</dd></div>
          <div><dt>Missing salary</dt><dd>{{ source.missing_salary }} / {{ source.observations }}</dd></div>
        </template>
      </dl>
    </article>
  </aside>
</template>

<style scoped>
.provider {
  border-top: 1px solid var(--border);
  padding-block: 0.75rem;
}

.provider h3 {
  margin-bottom: 0.15rem;
}
.status {
  text-transform: capitalize;
  font-weight: 600;
}

.coverage-detail { color: var(--muted); }
</style>
