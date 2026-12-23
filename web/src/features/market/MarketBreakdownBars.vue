<script setup lang="ts">
import { computed } from 'vue'
import { bucketLabel, rankedBarMaximum } from '@/features/market/utils/marketBreakdownSections'
import { breakdownJobsUrl } from '@/features/market/utils/marketBreakdownQuery'
import type { MarketBucket } from '@/api/types/responses'

const props = defineProps<{
  rows: { bucket: MarketBucket; observed: string }[]
  sampleSize: number
  sharedWindow?: string
  ranked?: boolean
}>()

const rankedMaximum = computed(() => rankedBarMaximum(props.rows))
</script>

<template>
  <div v-if="ranked" class="ranked-chart">
    <div class="ranked-axis" aria-hidden="true">
      <span>0 jobs</span><span>{{ rankedMaximum.toLocaleString() }} jobs</span>
    </div>
    <ul class="ranked-bars">
      <li v-for="{ bucket, observed } in rows" :key="bucket.value">
        <a class="ranked-link" :href="breakdownJobsUrl(bucket)">
          <span>{{ bucketLabel(bucket) }}</span>
          <span class="ranked-count">{{ bucket.jobs.toLocaleString() }} {{ bucket.jobs === 1 ? 'job' : 'jobs' }}</span>
        </a>
        <div class="ranked-track" aria-hidden="true">
          <div class="ranked-bar" :style="{ width: `${100 * bucket.jobs / rankedMaximum}%` }" />
        </div>
        <small v-if="!sharedWindow">Observed {{ observed }}</small>
      </li>
    </ul>
  </div>
  <div v-else class="chart">
    <div class="axis" aria-hidden="true">
      <span>100%</span>
      <span>50%</span>
      <span>0%</span>
    </div>
    <ul class="bars">
      <li v-for="{ bucket, observed } in rows" :key="bucket.value">
        <a
          class="bar-link"
          :href="breakdownJobsUrl(bucket)"
          :aria-label="`${bucketLabel(bucket)}: ${bucket.jobs.toLocaleString()} ${bucket.jobs === 1 ? 'job' : 'jobs'}`"
        >
          <span class="track" aria-hidden="true">
            <span class="bar" :style="{ height: `${100 * bucket.jobs / sampleSize}%` }">
              <span class="count">{{ bucket.jobs.toLocaleString() }}</span>
            </span>
          </span>
          <span class="category">{{ bucketLabel(bucket) }}</span>
        </a>
        <small v-if="!sharedWindow">Observed {{ observed }}</small>
      </li>
    </ul>
  </div>
</template>

<style scoped>
.ranked-chart { margin-block-start: .75rem; }
.ranked-axis {
  display: flex;
  justify-content: space-between;
  color: var(--muted);
  font-size: .75rem;
  border-block-end: 1px solid var(--border);
  padding-block-end: .25rem;
}
.ranked-bars { list-style: none; padding: 0; margin: .55rem 0 0; display: grid; gap: .75rem; }
.ranked-link { display: flex; justify-content: space-between; align-items: baseline; gap: .75rem; }
.ranked-count { flex: none; font-variant-numeric: tabular-nums; }
.ranked-track { height: .45rem; margin-block-start: .2rem; border-radius: .25rem; background: var(--disabled); }
.ranked-bar { height: 100%; border-radius: inherit; background: var(--accent); }
.ranked-link:is(:hover, :focus-visible) + .ranked-track .ranked-bar { background: var(--focus); }
.chart {
  --plot-height: 9rem;
  --plot-top: 1.5rem;
  display: grid;
  grid-template-columns: auto minmax(0, 1fr);
  gap: .35rem;
}
.axis {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  height: var(--plot-height);
  margin-block-start: var(--plot-top);
  color: var(--muted);
  font-size: .75rem;
  line-height: 1;
  text-align: end;
}
.bars {
  display: grid;
  grid-auto-flow: column;
  grid-auto-columns: minmax(6.5rem, 1fr);
  list-style: none;
  margin: 0;
  padding: var(--plot-top) 0 .4rem;
  overflow-x: auto;
  scroll-padding-inline: .25rem;
}
.bars li { min-width: 0; padding-block-end: .25rem; text-align: center; }
.bar-link { display: block; outline-offset: -2px; }
.track {
  display: flex;
  justify-content: center;
  align-items: end;
  height: var(--plot-height);
  border-block-end: 1px solid var(--control-border);
  background: linear-gradient(var(--border), var(--border)) center / 100% 1px no-repeat;
}
.bar {
  display: block;
  position: relative;
  width: min(60%, 3.5rem);
  border-radius: .25rem .25rem 0 0;
  background: var(--accent);
}
.bar-link:is(:hover, :focus-visible) .bar { background: var(--focus); }
.count {
  position: absolute;
  bottom: 100%;
  left: 50%;
  transform: translateX(-50%);
  color: var(--text);
  font-variant-numeric: tabular-nums;
}
.category { display: block; padding: .35rem .25rem; }
small { display: block; padding-inline: .25rem; color: var(--muted); }
</style>
