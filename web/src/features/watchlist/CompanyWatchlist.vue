<script setup lang="ts">
import { Trash2 } from '@lucide/vue'
import IconButton from '@/shared/IconButton.vue'
import { jobsLink, useCompanyWatchlist } from '@/features/watchlist/utils/useCompanyWatchlist'
import { listingText } from '@/shared/utils/display'
import { companyKey } from '@/features/watchlist/utils/companyWatchlist'

const { sorted, storageError, list, heading, announcement, remove } = useCompanyWatchlist()
</script>

<template>
  <section class="panel" aria-labelledby="saved-companies">
    <h2 id="saved-companies" ref="heading" tabindex="-1">Saved companies</h2>
    <p>Your watchlist is saved in this browser.</p>
    <p v-if="storageError" role="alert">{{ storageError }}</p>
    <p v-if="announcement" role="status">{{ announcement }}</p>
    <ul v-if="sorted.length" ref="list" class="companies">
      <li v-for="(company, index) in sorted" :key="companyKey(company)">
        <a :href="jobsLink(company)" :aria-label="`View jobs at ${listingText(company)}`">
          {{ listingText(company) }}
        </a>
        <IconButton
          plain
          class="delete-action"
          :icon="Trash2"
          :label="`Remove ${listingText(company)} from watchlist`"
          tooltip="Remove from watchlist"
          align="end"
          @click="remove(company, index)"
        />
      </li>
    </ul>
    <p v-else-if="!storageError">Open a listing in <a href="/">Jobs</a> to save its company.</p>
  </section>
</template>

<style scoped>
.companies {
  padding: 0;
  list-style: none;
}
.companies li {
  border-top: 1px solid var(--border);
  padding-block: .75rem;
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: .5rem 1rem;
  overflow-wrap: anywhere;
}
</style>
