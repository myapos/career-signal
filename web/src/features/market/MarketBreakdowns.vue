<script setup lang="ts">
import { computed } from 'vue'
import type { MarketBucket, Provider, SalarySummary } from '@/api/types/responses'
import { breakdownJobsUrl, options } from '@/features/market/utils/marketBreakdownQuery'
import { useBreakdownSelection } from '@/features/market/utils/useBreakdownSelection'
import { bucketLabel, buildBreakdownSections } from '@/features/market/utils/marketBreakdownSections'
import MarketSalary from '@/features/market/MarketSalary.vue'

const props = defineProps<{
  buckets: MarketBucket[]
  sampleSize: number
  salary?: SalarySummary
  providers?: Provider[]
}>()
const selected = useBreakdownSelection()
const sections = computed(() => buildBreakdownSections(props.buckets, selected.value))
</script>

<template>
  <section class="market-breakdowns" aria-labelledby="breakdowns-heading">
    <h2 id="breakdowns-heading">Market breakdowns</h2>
    <p v-if="sampleSize === 0">Market breakdowns will appear when jobs are available. Use Sync now to fetch listings.</p>
    <p v-else class="breakdown-note">{{ sampleSize.toLocaleString() }} canonical jobs from current provider snapshots. Unknown means the provider data did not include a value.</p>
    <fieldset v-if="sampleSize > 0 && (buckets.length || salary)" class="breakdown-picker">
      <legend>Breakdowns to display</legend>
      <div class="breakdown-options">
        <label v-for="dimension in options" :key="dimension.field">
          <input v-model="selected" type="checkbox" :value="dimension.field">
          {{ dimension.label }}
        </label>
      </div>
    </fieldset>
    <p v-if="sampleSize > 0 && !buckets.length && !salary">No breakdown data is available.</p>
    <p v-else-if="sampleSize > 0 && !selected.length">Select a breakdown to see its table.</p>
    <div v-else-if="sampleSize > 0" class="breakdown-grid">
      <section
        v-for="section in sections"
        :key="section.field"
        class="panel breakdown-card"
        :aria-labelledby="`breakdown-${section.field}`"
      >
        <h3 :id="`breakdown-${section.field}`">{{ section.label }}</h3>
        <p v-if="section.field === 'role'" class="breakdown-note">
          Counts group exact job titles and ignore differences in capitalization.
        </p>
        <p v-if="section.field === 'skill'" class="breakdown-note">
          Counts cover explicit mentions in job titles. A job can count toward several skills.
        </p>
        <p v-if="section.sharedWindow" :id="`observed-${section.field}`" class="breakdown-note">
          Observed {{ section.sharedWindow }}
        </p>
        <p v-if="!section.rows.length">No data available.</p>
        <table
          v-else
          :aria-labelledby="`breakdown-${section.field}`"
          :aria-describedby="section.sharedWindow ? `observed-${section.field}` : undefined"
        >
          <thead>
            <tr>
              <th scope="col">{{ section.filter }}</th>
              <th scope="col" class="breakdown-count">Jobs</th>
              <th v-if="!section.sharedWindow" scope="col">Observed</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="{ bucket, observed } in section.rows" :key="bucket.value">
              <th scope="row">
                <a
                  class="job-link"
                  :href="breakdownJobsUrl(bucket)"
                  :aria-label="`Browse ${bucket.jobs} ${bucket.jobs === 1 ? 'job' : 'jobs'} · ${section.filter}: ${bucketLabel(bucket)}`"
                >{{ bucketLabel(bucket) }}</a>
              </th>
              <td class="breakdown-count">{{ bucket.jobs.toLocaleString() }}</td>
              <td v-if="!section.sharedWindow">{{ observed }}</td>
            </tr>
          </tbody>
        </table>
      </section>
      <MarketSalary
        v-if="selected.includes('salary')"
        :salary="salary"
        :sample-size="sampleSize"
        :providers="providers"
      />
    </div>
  </section>
</template>

<style scoped>
.market-breakdowns {
  min-width: 0;
  overflow-wrap: anywhere;
}
.breakdown-picker {
  border: 0;
  padding: 0;
  min-inline-size: 0;
  margin: .85rem 0 1rem;
}
.breakdown-picker legend { padding: 0; font-weight: 650; }
.breakdown-options {
  display: flex;
  flex-wrap: wrap;
  gap: 0 .9rem;
}
.breakdown-options label {
  display: inline-flex;
  align-items: center;
  gap: .45rem;
  min-height: 44px;
  cursor: pointer;
}
.breakdown-options input {
  flex: none;
  min-height: 0;
  width: 1.1rem;
  height: 1.1rem;
  margin: 0;
}
.breakdown-options input:focus-visible {
  outline: 2px solid var(--focus);
  outline-offset: 3px;
}
.breakdown-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 19rem), 1fr));
  align-items: start;
  gap: 1rem;
}

.breakdown-card table { width: 100%; border-collapse: collapse; }
.breakdown-card th, .breakdown-card td {
  padding: .5rem .3rem;
  border-bottom: 1px solid var(--border);
  text-align: left;
}
.breakdown-card tbody tr:last-child > * { border-bottom: 0; }
.breakdown-card .breakdown-count {
  text-align: right;
  font-variant-numeric: tabular-nums;
}
</style>
