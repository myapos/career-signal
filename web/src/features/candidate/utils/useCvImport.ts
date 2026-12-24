import { onScopeDispose, ref } from 'vue'
import { ApiError, previewDocument, type CvDocumentFormat } from '@/api/client'

const compareSkills = new Intl.Collator('en', { sensitivity: 'base' }).compare
const maxFileSize = 2 * 1024 * 1024
const fileTooLarge = 'This file is too large. Choose a PDF, DOCX, or ODT up to 2 MiB.'

interface Suggestion {
  skill: string
  line: number
  excerpt: string
}

export function useCvImport() {
  const suggestions = ref<Suggestion[]>()
  const checked = ref<string[]>([])
  const busy = ref(false)
  const error = ref('')
  let active: AbortController | undefined

  function clear() {
    active?.abort()
    active = undefined
    busy.value = false
    suggestions.value = undefined
    checked.value = []
    error.value = ''
  }
  onScopeDispose(clear)

  async function preview(file: File, token: string) {
    clear()
    const kind = file.name.split('.').pop()?.toLowerCase()
    if (file.size > maxFileSize) {
      error.value = fileTooLarge
      return
    }
    if (!/\.(pdf|docx|odt)$/i.test(file.name) || (kind !== 'pdf' && kind !== 'docx' && kind !== 'odt') || !file.size) {
      error.value = 'Choose a non-empty PDF, DOCX, or ODT.'
      return
    }
    const format: CvDocumentFormat = kind
    const controller = new AbortController()
    active = controller
    busy.value = true
    try {
      const result = await previewDocument<{ skills: Suggestion[] }>(file, format, token, controller.signal)
      if (!controller.signal.aborted) {
        suggestions.value = result.skills.sort((a, b) => compareSkills(a.skill, b.skill))
      }
    } catch (reason) {
      if (controller.signal.aborted) return
      if (reason instanceof ApiError && [401, 403].includes(reason.status)) {
        error.value = 'Sign in again to import a CV.'
      } else if (reason instanceof ApiError && reason.status === 413) {
        error.value = fileTooLarge
      } else if (reason instanceof ApiError && reason.status === 422) {
        error.value = 'Use a valid PDF, DOCX, or ODT with selectable text. For scans, enter skills manually.'
      } else {
        error.value = 'We couldn’t read your CV. Try again or enter skills manually.'
      }
    } finally {
      if (!controller.signal.aborted) busy.value = false
    }
  }

  function choose(event: Event, token: string) {
    const input = event.target as HTMLInputElement
    const file = input.files?.[0]
    input.value = ''
    if (file) void preview(file, token)
  }

  function apply(existing: string[], additions = checked.value) {
    const merged = [...new Set([...existing, ...additions])]
    clear()
    return merged.sort(compareSkills)
  }

  function applyAll(existing: string[]) {
    return apply(existing, suggestions.value?.map(item => item.skill) ?? [])
  }

  return { suggestions, checked, error, busy, choose, preview, clear, apply, applyAll }
}
