<script setup lang="ts">
import { nextTick, ref } from 'vue'
import { MessageCircle, Search, Trash2, X } from '@lucide/vue'
import { safeLink, date } from '@/shared/utils/display'
import IconButton from '@/shared/IconButton.vue'
import { useJobAssistant } from '@/features/assistant/utils/useJobAssistant'

const {
  open,
  question,
  consent,
  busy,
  error,
  retryAvailable,
  turns,
  onHistoryKeydown,
  search,
  clear,
} = useJobAssistant()
const launcher = ref<HTMLButtonElement>()
const input = ref<HTMLTextAreaElement>()

async function openPanel() {
  open.value = true
  await nextTick()
  input.value?.focus()
}

async function closePanel() {
  open.value = false
  await nextTick()
  launcher.value?.focus()
}

</script>

<template>
  <aside class="assistant" aria-label="Job search assistant">
    <section v-if="open" class="panel chat" aria-labelledby="assistant-title" @keydown.esc="closePanel">
      <header class="chat-header">
        <h2 id="assistant-title">Job search assistant</h2>
        <button class="icon" type="button" aria-label="Close assistant" title="Close assistant" @click="closePanel"><X :size="20" /></button>
      </header>
      <p class="notice">Your question, recent questions, and up to 200 stored job titles may be sent to configured cloud AI providers for interpretation. Job titles can contain identifying information. CareerSignal may use another provider when needed; the provider and model are shown with results. Don’t include your CV, contact details, or other personal information.</p>
      <div class="history" aria-live="polite" aria-relevant="additions">
        <p v-if="!turns.length">Try “Find remote Python jobs in France”. Results use the listings currently stored in CareerSignal.</p>
        <article v-for="(turn, index) in turns" :key="index" class="turn">
          <p><strong>You:</strong> {{ turn.question }}</p>
          <p><strong>Search filters:</strong>
            <span v-if="turn.result.filters.query"> company: {{ turn.result.filters.query }};</span>
            <span v-if="turn.result.role_matching"> AI-selected job titles;</span>
            <span v-if="turn.result.filters.skill"> skill: {{ turn.result.filters.skill }};</span>
            <span v-if="turn.result.filters.location"> listing location: {{ turn.result.filters.location }};</span>
            <span v-if="turn.result.filters.eligibility"> applicant eligibility: {{ turn.result.filters.eligibility }};</span>
            <span v-if="turn.result.filters.work_policy"> work policy: {{ turn.result.filters.work_policy }};</span>
            <span v-if="![turn.result.filters.query, turn.result.role_matching, turn.result.filters.skill, turn.result.filters.location, turn.result.filters.eligibility, turn.result.filters.work_policy].some(Boolean)"> none</span>
          </p>
          <details v-if="turn.result.role_matching">
            <summary>AI-selected titles: {{ turn.result.role_matching.selected_titles.length }} of {{ turn.result.role_matching.candidate_count }} considered</summary>
            <p>AI role matching may include or miss relevant titles. Only selected titles are counted.</p>
            <ul><li v-for="title in turn.result.role_matching.selected_titles" :key="title">{{ title }}</li></ul>
            <p v-for="(model, i) in turn.result.role_matching.models" :key="i">Title matching: {{ model.provider }} / {{ model.model }}<template v-if="model.cached"> · cached</template><template v-if="model.fallback_reason"> · {{ model.fallback_reason }}</template></p>
          </details>
          <p v-if="turn.result.filters.location">Listing location refers to the location recorded for the job, not necessarily the employer's headquarters.</p>
          <p v-if="turn.result.filters.eligibility">Eligibility matches exact provider-reported regions. Broader regions and listings without eligibility information are excluded.</p>
          <p v-if="turn.result.filters.unsupported.length">Could not filter by: {{ turn.result.filters.unsupported.join(', ') }}.</p>
          <p>{{ turn.result.total }} matching stored listings. Showing up to 10; coverage may be incomplete. Filters above show what was applied.</p>
          <p v-if="!turn.result.total && turn.result.filters.location && turn.result.filters.eligibility">No stored listing matched every filter. Listing location and applicant eligibility are separate constraints; remove one to broaden the search.</p>
          <ul v-if="turn.result.jobs.length" class="results">
            <li v-for="job in turn.result.jobs" :key="job.id">
              <a v-if="safeLink(job.display_source_url)" :href="safeLink(job.display_source_url)" target="_blank" rel="noopener noreferrer">{{ job.title }} at {{ job.company }} <span class="sr-only">(opens in a new tab)</span></a>
              <strong v-else>{{ job.title }} at {{ job.company }}</strong>
              <small>{{ job.location_text || 'Location unspecified' }} · {{ job.work_policy || 'Work policy unspecified' }} · {{ job.display_provider_id }}<template v-if="job.observed_at"> · observed {{ date(job.observed_at) }}</template><template v-if="job.stale"> · stale</template></small>
            </li>
          </ul>
          <small>Interpreted by {{ turn.result.provider }} / {{ turn.result.model }}<template v-if="turn.result.planning_cached"> · cached interpretation</template>. Results are from CareerSignal’s stored data.</small>
          <small v-if="turn.result.fallback_reason">{{ turn.result.fallback_reason }}</small>
        </article>
      </div>
      <form @submit.prevent="search">
        <label for="assistant-question">Your job search question</label>
        <textarea id="assistant-question" ref="input" v-model="question" maxlength="500" rows="2" :disabled="busy" aria-describedby="assistant-question-hint" @keydown.enter.exact.prevent="search" @keydown="onHistoryKeydown" />
        <small id="assistant-question-hint" class="keyboard-hint">Press Enter to search; use Shift+Enter for a new line. Use Up and Down to browse previous questions.</small>
        <label class="consent"><input v-model="consent" type="checkbox" :disabled="busy"> I agree to send search questions, recent questions, and candidate job titles to configured cloud AI providers until I uncheck this or leave the page.</label>
        <p v-if="error" class="error" role="alert">{{ error }}</p>
        <button v-if="retryAvailable" type="button" :disabled="busy || !consent" @click="search">Retry search</button>
        <p v-if="busy" role="status">Searching…</p>
        <div class="actions">
          <IconButton :icon="Search" label="Search jobs" type="submit" plain :disabled="busy || !consent || !question.trim()" />
          <IconButton :icon="Trash2" label="Clear conversation" class="delete-action" align="end" plain :disabled="busy || !turns.length" @click="clear" />
        </div>
      </form>
    </section>
    <button v-else ref="launcher" class="launcher" type="button" aria-label="Open job search assistant" @click="openPanel"><MessageCircle :size="19" /> Job assistant</button>
  </aside>
</template>

<style scoped>
.assistant { position: fixed; right: 1rem; bottom: 1rem; z-index: 20; }
.chat { width: min(28rem, calc(100vw - 2rem)); max-height: min(44rem, calc(100dvh - 2rem)); display: flex; flex-direction: column; padding: 1rem; box-shadow: 0 5px 25px #0003; }
.chat-header, .actions { display: flex; align-items: center; gap: .5rem; }
.chat-header { justify-content: space-between; }
.actions { justify-content: flex-end; }
h2 { font-size: 1.1rem; margin: 0; }
.icon { border: 0; background: transparent; color: var(--text); padding: .2rem; }
.notice, small { color: var(--muted); font-size: .8rem; }
.notice { margin-top: .5rem; }
.keyboard-hint { margin-top: -.2rem; }
.history { overflow-y: auto; min-height: 3rem; margin-bottom: .5rem; }
.turn { border-top: 1px solid var(--border); padding-top: .7rem; margin-top: .7rem; }
.results { padding-left: 1.2rem; }
.results li { margin-bottom: .6rem; }
.results small { display: block; }
form { display: grid; gap: .4rem; }
textarea { width: 100%; resize: vertical; font: inherit; color: var(--text); background: var(--surface); border: 1px solid var(--control-border); border-radius: .3rem; padding: .45rem; }
.consent { display: flex; align-items: start; gap: .4rem; font-size: .8rem; }
.consent input { flex: none; margin-top: .25rem; }
.actions :deep(.icon-button:disabled) { background: transparent; color: var(--muted); opacity: .55; }
.actions :deep(.tooltip) { inset-block-start: auto; inset-block-end: 100%; padding-block: 0 .25rem; }
.error { color: var(--error-icon); }
.launcher { display: inline-flex; align-items: center; gap: .45rem; box-shadow: 0 3px 12px #0003; }
.sr-only { position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px; overflow: hidden; clip: rect(0, 0, 0, 0); white-space: nowrap; border: 0; }
</style>
