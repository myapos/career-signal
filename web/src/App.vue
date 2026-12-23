<script setup lang="ts">
import LoadingRows from '@/shared/LoadingRows.vue'
import RetryAlert from '@/shared/RetryAlert.vue'
import { onMounted, ref } from 'vue'
import RefreshControls from '@/features/refresh/RefreshControls.vue'
import { useMarketData } from '@/features/market/utils/useMarketData'
import JobBrowser from '@/features/jobs/JobBrowser.vue'
import MarketBreakdowns from '@/features/market/MarketBreakdowns.vue'
import MarketSummary from '@/features/market/MarketSummary.vue'
import ProviderCoverage from '@/features/market/ProviderCoverage.vue'
import ThemeToggle from '@/features/theme/ThemeToggle.vue'
import CompanyWatchlist from '@/features/watchlist/CompanyWatchlist.vue'

const { summary, providers, marketError, loadMarket } = useMarketData()
const refreshRevision = ref(0)

function refreshDashboard() {
  refreshRevision.value++
  void loadMarket()
}
const path = window.location.pathname.replace(/\/$/, '')
const isMarket = path === '/market'
const isWatchlist = path === '/watchlist'
document.title = `CareerSignal · ${isWatchlist ? 'Watchlist' : isMarket ? 'Market' : 'Jobs'}`

onMounted(() => {
  if (!isWatchlist) void loadMarket()
})
</script>

<template>
  <header class="masthead">
    <div class="frame">
      <a class="brand" href="/">
        <img src="/careersignal-mark.png" width="32" height="32" alt="">
        <strong>CareerSignal</strong>
      </a>
      <nav class="page-nav" aria-label="Main navigation">
        <a href="/" :aria-current="isMarket || isWatchlist ? undefined : 'page'">Jobs</a>
        <a href="/market" :aria-current="isMarket ? 'page' : undefined">Market</a>
        <a href="/watchlist" :aria-current="isWatchlist ? 'page' : undefined">Watchlist</a>
      </nav>
      <ThemeToggle />
    </div>
  </header>

  <main class="frame">
    <div class="page-heading">
      <h1>{{ isWatchlist ? 'Company watchlist' : isMarket ? 'Market intelligence' : 'Job market' }}</h1>
      <RefreshControls v-if="!isWatchlist" :providers="providers" @finished="refreshDashboard" />
    </div>
    <MarketSummary v-if="summary && !isMarket" :summary="summary" />
    <RetryAlert
      v-if="marketError"
      :severity="summary || providers ? 'warning' : 'error'"
      retry-label="Retry market data"
      @retry="loadMarket"
    >
      {{ summary || providers ? 'Some market data could not be loaded.' : 'Market data could not be loaded.' }}
    </RetryAlert>

    <div v-if="isMarket" class="workspace">
      <MarketBreakdowns
        v-if="summary"
        :buckets="summary.breakdowns ?? []"
        :salary="summary.salary"
        :providers="providers"
        :sample-size="summary.current_totals.canonical_jobs"
      />
      <div v-else-if="!marketError" class="panel">
        <LoadingRows label="Loading market breakdowns…" />
      </div>
      <ProviderCoverage :providers="providers" :summary="summary" :market-error="marketError" />
    </div>
    <CompanyWatchlist v-else-if="isWatchlist" class="watchlist-page" />
    <JobBrowser
      v-else
      :providers="providers"
      :eligibility-options="summary?.eligibility_options"
      :current-job-count="summary?.current_totals.canonical_jobs"
      :refresh-revision="refreshRevision"
    />
  </main>
</template>

<style scoped>
.frame {
  max-width: 76rem;
  margin-inline: auto;
  padding-inline: clamp(1rem, 4vw, 3rem);
}
.masthead {
  color: var(--header-text);
  background: var(--header);
}
.masthead .frame {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem 1.4rem;
  padding-block: 1rem;
}
.masthead .brand {
  display: inline-flex;
  align-items: center;
  gap: .55rem;
  color: var(--header-text);
  text-decoration: none;
  white-space: nowrap;
}
.brand img {
  flex: none;
  border: 1px solid var(--header-muted);
  border-radius: .5rem;
}
.brand strong { font-size: 1.25rem; }
main {
  padding-block: 2rem 4rem;
}

.page-heading {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  justify-content: space-between;
  column-gap: .5rem;
  margin-block-end: 1rem;
}
.page-heading h1 { margin-block-end: 0; }

.workspace {
  display: grid;
  gap: 1rem;
  grid-template-columns: minmax(0, 3fr) minmax(0, 2fr);
  align-items: start;
}

.page-nav {
  display: flex;
  flex-wrap: wrap;
  gap: .35rem;
}
.page-nav a {
  padding: .3rem .6rem;
  color: var(--header-text);
  border-radius: .3rem;
  text-decoration: none;
}
.page-nav a[aria-current="page"] {
  color: var(--header);
  background: var(--header-muted);
  font-weight: 650;
}
.page-nav a:hover { text-decoration: underline; }
.watchlist-page { max-width: 62rem; }

@media (max-width: 52rem) {
  .workspace {
    grid-template-columns: minmax(0, 1fr);
  }
}

@media (max-width: 30rem) {
  main {
    padding-block: 1.25rem 2.5rem;
  }
  .masthead .frame {
    column-gap: 0.75rem;
  }
}
</style>
