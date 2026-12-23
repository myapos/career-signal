<script setup lang="ts">
import { computed } from 'vue'
import type { Provider, SalarySummary } from '@/api/types/responses'

import { providerName } from '@/shared/utils/display'
import { countPublishedPay, observationWindow, salaryJobsUrl } from '@/features/market/utils/marketSalary'

const props = defineProps<{
  salary?: SalarySummary
  sampleSize: number
  providers?: Provider[]
}>()

const covered = computed(() => countPublishedPay(props.salary))
const number = new Intl.NumberFormat(undefined, { maximumFractionDigits: 2 })
const percent = new Intl.NumberFormat(undefined, { style: 'percent', maximumFractionDigits: 1 })
</script>

<template>
  <section class="panel salary-breakdown" aria-labelledby="breakdown-salary">
    <h3 id="breakdown-salary">Published pay</h3>
    <p v-if="!salary">Published pay data is unavailable.</p>
    <template v-else>
      <p class="breakdown-note">
        {{ number.format(covered) }} of {{ number.format(sampleSize) }} current jobs
        <template v-if="sampleSize">({{ percent.format(covered / sampleSize) }})</template>
        have a comparable published minimum.
      </p>
      <p v-if="!salary.groups.length">No comparable published minimums in the current snapshot.</p>
      <template v-else>
        <p class="breakdown-note">
          Figures summarize published minimums in the current snapshot. Currency and pay period are kept separate.
          Median and range are shown for groups of at least {{ salary.minimum_sample }} jobs.
        </p>
        <article v-for="group in salary.groups" :key="`${group.currency}/${group.period}`" class="salary-group">
          <h4>{{ group.currency }} per {{ group.period }}</h4>
          <p v-if="group.median_minimum === null">Small sample</p>
          <dl v-else class="salary-statistics">
            <div><dt>Median minimum</dt><dd>{{ number.format(Number(group.median_minimum)) }}</dd></div>
            <div>
              <dt>Range of minimums</dt>
              <dd>{{ number.format(Number(group.lowest_minimum)) }} – {{ number.format(Number(group.highest_minimum)) }}</dd>
            </div>
          </dl>
          <p class="breakdown-note">
            Observed {{ observationWindow(group) }}.
            Sources:
            <span v-for="(count, provider, index) in group.sources" :key="provider">
              {{ index ? ' · ' : '' }}{{ providerName(provider, providers) }}
              ({{ number.format(count) }})
            </span>
          </p>
          <a
            :href="salaryJobsUrl(group)"
            :aria-label="`Browse ${group.jobs} ${group.jobs === 1 ? 'job' : 'jobs'} with published pay in ${group.currency} per ${group.period}`"
          >Browse {{ number.format(group.jobs) }} {{ group.jobs === 1 ? 'job' : 'jobs' }}</a>
        </article>
      </template>
    </template>
  </section>
</template>

<style scoped>
.salary-breakdown { grid-column: 1 / -1; }
.salary-group { border-top: 1px solid var(--border); padding-top: .75rem; margin-top: .75rem; }
.salary-group h4 { margin: 0 0 .45rem; }
.salary-statistics { display: flex; flex-wrap: wrap; gap: .5rem 1.5rem; margin: 0 0 .6rem; }
.salary-statistics dd { margin: 0; font-weight: 650; font-variant-numeric: tabular-nums; }
</style>
