<script setup lang="ts">
import { computed } from 'vue'
import type { MarketBucket, SkillRelationships } from '@/api/types/responses'
import { breakdownJobsUrl } from '@/features/market/utils/marketBreakdownQuery'
import { bucketLabel } from '@/features/market/utils/marketBreakdownSections'
import { skillBubbleLayout, skillBubbleSize } from '@/features/market/utils/skillBubbleLayout'

import MarketSkillRelationships from "@/features/market/MarketSkillRelationships.vue"
const props = defineProps<{ buckets: MarketBucket[]; sampleSize: number; relationships?: SkillRelationships }>()
const bubbles = computed(() => skillBubbleLayout(props.buckets))
</script>

<template>
  <details class="panel advanced-stats disclosure-reveal">
    <summary>Advanced Stats</summary>
    <h3>Skill demand</h3>
    <p v-if="!bubbles.length">Skill demand will appear when current listings mention tracked skills.</p>
    <template v-else>
      <p id="skill-bubble-note">
        Top skills mentioned in titles and available descriptions across {{ sampleSize.toLocaleString() }} canonical jobs.
        Circle area represents the number of matching jobs. A job can count toward several skills.
      </p>
      <div class="skill-layout">
        <svg
          :viewBox="`0 0 ${skillBubbleSize} ${skillBubbleSize}`"
          role="group"
          aria-label="Skill demand bubbles"
          aria-describedby="skill-bubble-note"
        >
          <a
            v-for="{ bucket, x, y, r } in bubbles"
            :key="bucket.value"
            :href="breakdownJobsUrl(bucket)"
            :aria-label="`${bucketLabel(bucket)}: ${bucket.jobs.toLocaleString()} matching jobs`"
            :transform="`translate(${x} ${y})`"
          >
            <title>{{ bucketLabel(bucket) }} · {{ bucket.jobs.toLocaleString() }} jobs</title>
            <circle :r="r" />
            <text v-if="r >= 30 && bucketLabel(bucket).length * 7 <= 2 * r - 12" text-anchor="middle" dominant-baseline="central" aria-hidden="true">
              {{ bucketLabel(bucket) }}
            </text>
          </a>
        </svg>
        <table aria-label="Skill demand counts">
          <thead><tr><th scope="col">Skill</th><th scope="col">Jobs</th></tr></thead>
          <tbody>
            <tr v-for="{ bucket } in bubbles" :key="bucket.value">
              <th scope="row"><a :href="breakdownJobsUrl(bucket)">{{ bucketLabel(bucket) }}</a></th>
              <td>{{ bucket.jobs.toLocaleString() }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </template>
    <MarketSkillRelationships v-if="relationships" :data="relationships" />
  </details>
</template>

<style scoped>
.advanced-stats summary { cursor: pointer; font-size: 1.2rem; font-weight: 650; }
.advanced-stats h3 { margin-block: 1rem .5rem; }
.skill-layout {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 16rem), 1fr));
  align-items: start;
  gap: 1rem;
}
svg { display: block; inline-size: min(100%, 22.5rem); margin-inline: auto; }
circle { fill: var(--button); stroke: var(--accent); stroke-width: 1.5; }
svg a:is(:hover, :focus-visible) circle { stroke: var(--focus); stroke-width: 3; }
text { fill: var(--button-text); font-size: .8rem; pointer-events: none; }
table { width: 100%; border-collapse: collapse; }
th, td { padding: .45rem .25rem; border-bottom: 1px solid var(--border); text-align: left; }
th:last-child, td { text-align: right; font-variant-numeric: tabular-nums; }
</style>
