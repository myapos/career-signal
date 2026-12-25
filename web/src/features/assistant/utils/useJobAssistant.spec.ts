// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from 'vitest'
import * as api from '@/api/client'
import { useJobAssistant } from '@/features/assistant/utils/useJobAssistant'

describe('job assistant', () => {
  afterEach(() => vi.restoreAllMocks())

  it('should require consent and send recent questions with an idempotency key', async () => {
    const post = vi.spyOn(api, 'postJson').mockResolvedValue({
      filters: { query: '', skill: 'Python', location: '', role_family: '', eligibility: '', work_policy: 'remote', unsupported: [] },
      jobs: [], total: 0, provider: 'openrouter', model: 'example:free',
    })
    const state = useJobAssistant()
    state.question.value = 'Remote Python jobs'
    await state.search()
    expect(post).not.toHaveBeenCalled()
    state.consent.value = true
    await state.search()
    expect(post).toHaveBeenCalledWith('/assistant/search', {
      questions: ['Remote Python jobs'],
      cloud_approved: true,
      title_cloud_approved: true,
    }, { 'Idempotency-Key': expect.any(String) })
    expect(state.consent.value).toBe(true)
    expect(state.turns.value).toHaveLength(1)
    state.question.value = 'In Greece?'
    await state.search()
    expect(post.mock.calls[1][1]).toEqual({
      questions: ['Remote Python jobs', 'In Greece?'],
      cloud_approved: true,
      title_cloud_approved: true,
    })
    state.clear()
    expect(state.turns.value).toEqual([])
    expect(state.consent.value).toBe(true)
    state.consent.value = false
    state.question.value = 'Another search'
    await state.search()
    expect(post).toHaveBeenCalledTimes(2)
    expect(useJobAssistant().consent.value).toBe(false)
  })

  it('should retain a failed question and consent for a manual retry', async () => {
    const post = vi.spyOn(api, 'postJson')
      .mockRejectedValueOnce(new api.ApiError(503, 'Provider unavailable'))
      .mockResolvedValueOnce({
        filters: { query: '', skill: '', location: '', role_family: '', eligibility: '', work_policy: '', unsupported: [] },
        jobs: [], total: 0, provider: 'openrouter', model: 'example:free',
      })
    const state = useJobAssistant()
    state.question.value = 'Python jobs'
    state.consent.value = true
    await state.search()
    expect(state.error.value).toBe('Provider unavailable')
    expect(state.retryAvailable.value).toBe(true)
    expect(state.question.value).toBe('Python jobs')
    expect(state.consent.value).toBe(true)
    expect(state.busy.value).toBe(false)
    await state.search()
    expect(post).toHaveBeenCalledTimes(2)
    expect(post.mock.calls[0][2]?.['Idempotency-Key']).not.toBe(
      post.mock.calls[1][2]?.['Idempotency-Key'],
    )
    expect(state.error.value).toBe('')
    expect(state.retryAvailable.value).toBe(false)
    expect(state.turns.value).toHaveLength(1)
    expect(state.question.value).toBe('')
  })

  it('should not offer retry for non-retryable client errors', async () => {
    vi.spyOn(api, 'postJson').mockRejectedValue(new api.ApiError(422, 'Invalid request'))
    const state = useJobAssistant()
    state.question.value = 'Python jobs'
    state.consent.value = true
    await state.search()
    expect(state.error.value).toBe('Invalid request')
    expect(state.retryAvailable.value).toBe(false)
    expect(state.question.value).toBe('Python jobs')
  })

  it('should offer retry for candidate changes and network failures', async () => {
    vi.spyOn(api, 'postJson')
      .mockRejectedValueOnce(new api.ApiError(409, 'Job titles changed during matching; try again.'))
      .mockRejectedValueOnce(new api.ApiError(500, 'Request failed'))
      .mockRejectedValueOnce(new TypeError('Network request failed'))
    const state = useJobAssistant()
    state.question.value = 'Python jobs'
    state.consent.value = true
    await state.search()
    expect(state.retryAvailable.value).toBe(true)
    await state.search()
    expect(state.retryAvailable.value).toBe(true)
    await state.search()
    expect(state.retryAvailable.value).toBe(true)
    expect(state.question.value).toBe('Python jobs')
  })

  it('should browse conversation questions and restore the draft', async () => {
    vi.spyOn(api, 'postJson').mockResolvedValue({
      filters: { query: '', skill: '', location: '', role_family: '', eligibility: '', work_policy: '', unsupported: [] },
      jobs: [], total: 0, provider: 'openrouter', model: 'example:free',
    })
    const state = useJobAssistant()
    state.consent.value = true
    for (const question of ['First question', 'Second question']) {
      state.question.value = question
      await state.search()
    }
    state.question.value = 'Unsent draft'
    expect(state.navigateHistory('previous')).toBe(true)
    expect(state.question.value).toBe('Second question')
    expect(state.navigateHistory('previous')).toBe(true)
    expect(state.question.value).toBe('First question')
    expect(state.navigateHistory('previous')).toBe(false)
    expect(state.navigateHistory('next')).toBe(true)
    expect(state.question.value).toBe('Second question')
    expect(state.navigateHistory('next')).toBe(true)
    expect(state.question.value).toBe('Unsent draft')
    expect(state.navigateHistory('next')).toBe(false)
    state.navigateHistory('previous')
    state.clear()
    expect(state.navigateHistory('previous')).toBe(false)
    expect(state.question.value).toBe('')
  })

  it('should navigate history only at line boundaries without modifiers or a selection', async () => {
    vi.spyOn(api, 'postJson').mockResolvedValue({
      filters: { query: '', skill: '', location: '', role_family: '', eligibility: '', work_policy: '', unsupported: [] },
      jobs: [], total: 0, provider: 'openrouter', model: 'example:free',
    })
    const state = useJobAssistant()
    state.consent.value = true
    state.question.value = 'Previous question'
    await state.search()

    const field = document.createElement('textarea')
    field.value = 'First line\nSecond line'
    state.question.value = field.value
    field.addEventListener('keydown', state.onHistoryKeydown)
    const press = (key: string, options: KeyboardEventInit = {}) => {
      const event = new KeyboardEvent('keydown', { key, cancelable: true, ...options })
      field.dispatchEvent(event)
      return event.defaultPrevented
    }

    field.setSelectionRange(field.value.length, field.value.length)
    expect(press('ArrowUp')).toBe(false)
    field.setSelectionRange(0, 0)
    expect(press('ArrowUp', { shiftKey: true })).toBe(false)
    expect(press('ArrowUp', { isComposing: true })).toBe(false)
    field.setSelectionRange(0, 1)
    expect(press('ArrowUp')).toBe(false)
    expect(state.question.value).toBe('First line\nSecond line')
    field.setSelectionRange(0, 0)
    expect(press('ArrowUp')).toBe(true)
    expect(state.question.value).toBe('Previous question')

    field.value = 'Previous question\nanother line'
    field.setSelectionRange(0, 0)
    expect(press('ArrowDown')).toBe(false)
    field.setSelectionRange(field.value.length, field.value.length)
    expect(press('ArrowDown')).toBe(true)
    expect(state.question.value).toBe('First line\nSecond line')
  })

  it('should send only the five most recent distinct questions', async () => {
    const post = vi.spyOn(api, 'postJson').mockResolvedValue({
      filters: { query: '', skill: '', location: '', role_family: '', eligibility: '', work_policy: '', unsupported: [] },
      jobs: [], total: 0, provider: 'openrouter', model: 'example:free',
    })
    const state = useJobAssistant()
    state.consent.value = true

    for (const question of [
      'Find remote Python jobs in USA.',
      'Find remote Python jobs in USA.',
      'Find remote Python jobs in USA. Can I work from Greece? Explain',
    ]) {
      state.question.value = question
      await state.search()
    }

    expect(post.mock.calls[2][1]).toEqual({
      questions: [
        'Find remote Python jobs in USA.',
        'Find remote Python jobs in USA. Can I work from Greece? Explain',
      ],
      cloud_approved: true,
      title_cloud_approved: true,
    })

    for (const question of ['Second', 'Third', 'Fourth', 'Fifth', 'Sixth']) {
      state.question.value = question
      await state.search()
    }
    expect(post.mock.calls.at(-1)?.[1]).toEqual({
      questions: ['Second', 'Third', 'Fourth', 'Fifth', 'Sixth'],
      cloud_approved: true,
      title_cloud_approved: true,
    })
  })
})
