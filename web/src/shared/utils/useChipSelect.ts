import { computed, nextTick, ref, useTemplateRef, watch } from 'vue'

export function useChipSelect<T extends string | { value: string; label: string }>(
  props: {
    options: T[]
    selected: T[]
    limit?: number
    loading?: boolean
  },
  query: { value: string },
  select: (item: T) => void,
  listId: string,
) {
  const input = useTemplateRef<HTMLInputElement>('input')
  const open = ref(false)
  const active = ref(-1)
  const invalid = ref(false)
  let pending: string | null = null
  const label = (item: T) => typeof item === 'string' ? item : item.label
  const keyOf = (item: T) => typeof item === 'string' ? item : item.value
  const chosen = computed(() => new Set(props.selected.map(keyOf)))
  const full = computed(() => props.limit !== undefined && props.selected.length >= props.limit)

  function reset() {
    pending = null
    active.value = -1
    invalid.value = false
  }

  function show() {
    input.value?.focus()
    open.value = true
  }

  function close() {
    reset()
    open.value = false
  }

  function leave(event: FocusEvent) {
    if (event.currentTarget instanceof HTMLElement && event.relatedTarget instanceof Node
      && event.currentTarget.contains(event.relatedTarget)) return
    close()
  }

  function search(value: string) {
    reset()
    query.value = value
    open.value = true
  }

  function choose(item: T) {
    if (full.value || chosen.value.has(keyOf(item))) return
    select(item)
    query.value = ''
    close()
  }

  watch(() => props.options, () => { active.value = -1 })
  watch(() => props.loading, (loading) => {
    if (loading || pending === null) return
    if (pending === query.value.trim() && props.options.length === 1) choose(props.options[0])
    pending = null
  })

  async function move(direction: number) {
    pending = null
    open.value = true
    const last = props.options.length - 1
    if (last < 0 || props.loading) return
    active.value = active.value < 0 && direction < 0
      ? last
      : Math.max(0, Math.min(last, active.value + direction))
    await nextTick()
    document.getElementById(`${listId}-${active.value}`)?.scrollIntoView?.({ block: 'nearest' })
  }

  async function accept(event: KeyboardEvent) {
    if (event.isComposing || full.value) return
    event.preventDefault()
    if (input.value?.value !== query.value) await nextTick()
    if (!open.value) return
    const term = query.value.trim()
    if (props.loading) {
      if (term && open.value) pending = term
      return
    }
    const match = props.options[active.value] ?? (term && (props.options.length === 1
      ? props.options[0]
      : props.options.find((item) => label(item).toLowerCase() === term.toLowerCase())))
    if (match) choose(match)
    else invalid.value = true
  }

  return { input, open, active, invalid, label, keyOf, chosen, full, show, close, leave, search, choose, move, accept }
}
