<script setup lang="ts">
import { useDashboard } from '@/utils/useDashboard'
import LoadingRows from '@/shared/LoadingRows.vue'
import RetryAlert from '@/shared/RetryAlert.vue'
import RefreshControls from '@/features/refresh/RefreshControls.vue'
import JobBrowser from '@/features/jobs/JobBrowser.vue'
import MarketBreakdowns from '@/features/market/MarketBreakdowns.vue'
import MarketAdvancedStats from '@/features/market/MarketAdvancedStats.vue'
import MarketSummary from '@/features/market/MarketSummary.vue'
import ProviderCoverage from '@/features/market/ProviderCoverage.vue'
import { useTheme } from '@/features/theme/utils/useTheme'
import ThemeToggle from '@/features/theme/ThemeToggle.vue'
import SettingsMenu from '@/features/candidate/SettingsMenu.vue'
import MyAccount from '@/features/candidate/MyAccount.vue'
import CandidateProfile from '@/features/candidate/CandidateProfile.vue'
import CompanyWatchlist from '@/features/watchlist/CompanyWatchlist.vue'
import JobAssistant from '@/features/assistant/JobAssistant.vue'

const {
  summary, providers, marketError, loadMarket, refreshRevision,
  refreshDashboard, isMarket, isWatchlist, isCandidate, isAccount, title,
} = useDashboard(window.location.pathname)
const isJobSearch = !isMarket && !isWatchlist && !isCandidate && !isAccount
document.title = title
const { theme, toggle } = useTheme()

function reloadAfterSignOut() {
  window.location.reload()
}
</script>

<template>
  <header class="masthead">
    <div class="frame">
      <a class="brand" href="/">
        <img src="/careersignal-mark.png" width="32" height="32" alt="">
        <strong>CareerSignal</strong>
      </a>
      <nav class="page-nav" aria-label="Main navigation">
        <a href="/" :aria-current="isMarket || isWatchlist || isCandidate || isAccount ? undefined : 'page'">Jobs</a>
        <a href="/market" :aria-current="isMarket ? 'page' : undefined">Market</a>
        <a href="/watchlist" :aria-current="isWatchlist ? 'page' : undefined">Watchlist</a>
        <a href="/candidate" :aria-current="isCandidate ? 'page' : undefined">Candidate</a>
      </nav>
      <SettingsMenu :current="isAccount" @signed-out="reloadAfterSignOut" />
    </div>
  </header>

  <main class="frame">
    <div class="page-heading">
      <h1>{{ isAccount ? 'Settings' : isCandidate ? 'Candidate profile' : isWatchlist ? 'Company watchlist' : isMarket ? 'Market intelligence' : 'Job market' }}</h1>
      <RefreshControls v-if="isMarket" :providers="providers" @finished="refreshDashboard" />
    </div>
    <div v-if="isJobSearch" class="job-summary-row">
      <div v-if="summary" class="job-market-summary">
        <MarketSummary :summary="summary" />
      </div>
      <div class="job-refresh-controls">
        <RefreshControls :providers="providers" @finished="refreshDashboard" />
      </div>
    </div>
    <MarketSummary v-else-if="summary && !isMarket" :summary="summary" />
    <RetryAlert
      v-if="marketError"
      :severity="summary || providers ? 'warning' : 'error'"
      retry-label="Retry market data"
      @retry="loadMarket"
    >
      {{ summary || providers ? 'Some market data could not be loaded.' : 'Market data could not be loaded.' }}
    </RetryAlert>

    <div v-if="isMarket" class="workspace">
      <div class="market-content">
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
        <MarketAdvancedStats
          v-if="summary"
          :buckets="summary.breakdowns ?? []"
          :sample-size="summary.current_totals.canonical_jobs"
          :relationships="summary.skill_relationships"
        />
      </div>
      <ProviderCoverage :providers="providers" :summary="summary" :market-error="marketError" />
    </div>
    <CompanyWatchlist v-else-if="isWatchlist" />
    <div v-else-if="isAccount" class="settings-page">
      <MyAccount />
      <section id="appearance" class="panel appearance" aria-labelledby="appearance-heading">
        <h2 id="appearance-heading">Appearance</h2>
        <ThemeToggle :theme="theme" @toggle="toggle" />
      </section>
    </div>
    <CandidateProfile v-else-if="isCandidate" @signed-out="reloadAfterSignOut" />
    <JobBrowser
      v-else
      :providers="providers"
      :eligibility-options="summary?.eligibility_options"
      :current-job-count="summary?.current_totals.canonical_jobs"
      :refresh-revision="refreshRevision"
    />
  </main>
  <JobAssistant />
</template>

<style scoped>
.settings-page { display: grid; gap: 1rem; }
.appearance { display: flex; flex-wrap: wrap; align-items: center; gap: 1rem; }
.appearance h2 { font-size: 1.15rem; margin: 0; }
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
.job-summary-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: .35rem 1rem;
  margin-block-end: 1rem;
}
.job-market-summary { flex: 1 1 auto; min-width: 0; }
.job-market-summary :deep(.market-snapshot) { margin-block-end: 0; }
.job-refresh-controls {
  margin-inline-start: auto;
}

.workspace {
  display: grid;
  gap: 1rem;
  grid-template-columns: minmax(0, 3fr) minmax(0, 2fr);
  align-items: start;
}

.market-content { display: grid; gap: 1rem; min-width: 0; }

.page-nav {
  display: flex;
  flex-wrap: wrap;
  gap: .35rem;
}
.page-nav a {
  padding: .3rem .6rem;
  color: var(--header-text);
  border-radius: .3rem;
}
.page-nav a[aria-current="page"] {
  color: var(--header);
  background: var(--header-muted);
  font-weight: 650;
}

@media (max-width: 52rem) {
  .page-nav {
    order: 1;
    flex-basis: 100%;
  }
  .workspace {
    grid-template-columns: minmax(0, 1fr);
  }
}

@media (max-width: 30rem) {
  .page-heading {
    display: grid;
    grid-template-columns: minmax(0, 1fr) auto;
    align-items: center;
  }
  .page-heading h1 { overflow-wrap: anywhere; }
  .page-heading h1:has(+ .refresh-controls) {
    font-size: clamp(1.25rem, 6vw, 2rem);
  }
  main {
    padding-block: 1.25rem 2.5rem;
  }
  .masthead .frame {
    column-gap: 0.75rem;
  }
}
</style>
