import { ref } from 'vue'
import { postJson } from '@/api/client'

export interface AssistantJob {
  id: string
  title: string
  company: string
  location_text: string | null
  work_policy: string | null
  observed_at: string | null
  display_provider_id: string
  display_source_url: string
  stale: boolean
}

interface SearchResponse {
  filters: {
    query: string
    skill: string
    location: string
    role_family: string
    eligibility: string
    work_policy: string
    unsupported: string[]
  }
  jobs: AssistantJob[]
  total: number
  provider: string
  model: string
  fallback_reason?: string | null
}

export interface AssistantTurn {
  question: string
  result: SearchResponse
}

export function useJobAssistant() {
  const open = ref(false)
  const question = ref('')
  const consent = ref(false)
  const busy = ref(false)
  const error = ref('')
  const turns = ref<AssistantTurn[]>([])
  let historyIndex: number | null = null
  let historyDraft = ''

  function navigateHistory(direction: 'previous' | 'next'): boolean {
    if (busy.value || !turns.value.length) return false
    if (direction === 'previous') {
      if (historyIndex === 0) return false
      if (historyIndex === null) {
        historyDraft = question.value
        historyIndex = turns.value.length
      }
      historyIndex -= 1
      question.value = turns.value[historyIndex].question
      return true
    }
    if (historyIndex === null) return false
    historyIndex += 1
    if (historyIndex === turns.value.length) {
      historyIndex = null
      question.value = historyDraft
      historyDraft = ''
    } else {
      question.value = turns.value[historyIndex].question
    }
    return true
  }

  function onHistoryKeydown(event: KeyboardEvent) {
    const field = event.currentTarget
    if (
      !(field instanceof HTMLTextAreaElement) || event.isComposing ||
      event.altKey || event.ctrlKey || event.metaKey || event.shiftKey ||
      field.selectionStart !== field.selectionEnd
    ) return
    if (
      event.key === 'ArrowUp' &&
      !field.value.slice(0, field.selectionStart).includes('\n') &&
      navigateHistory('previous')
    ) {
      event.preventDefault()
    } else if (
      event.key === 'ArrowDown' &&
      !field.value.slice(field.selectionEnd).includes('\n') &&
      navigateHistory('next')
    ) {
      event.preventDefault()
    }
  }

  async function search() {
    const text = question.value.trim()
    if (!text || text.length > 500 || !consent.value || busy.value) return
    busy.value = true
    error.value = ''
    try {
      const seen = new Set<string>()
      const questions = [...turns.value.map((turn) => turn.question), text]
        .reverse()
        .filter((entry) => {
          const normalized = entry.trim().replace(/\s+/g, ' ').toLowerCase()
          if (seen.has(normalized)) return false
          seen.add(normalized)
          return true
        })
        .slice(0, 5)
        .reverse()
      const result = await postJson<SearchResponse>('/assistant/search', {
        questions,
        cloud_approved: true,
      }, { 'Idempotency-Key': crypto.randomUUID() })
      turns.value.push({ question: text, result })
      question.value = ''
      historyIndex = null
      historyDraft = ''
    } catch (reason) {
      error.value = reason instanceof Error ? reason.message : 'Search failed. Please try again.'
    } finally {
      busy.value = false
    }
  }

  function clear() {
    turns.value = []
    question.value = ''
    error.value = ''
    historyIndex = null
    historyDraft = ''
  }

  return {
    open,
    question,
    consent,
    busy,
    error,
    turns,
    navigateHistory,
    onHistoryKeydown,
    search,
    clear,
  }
}
