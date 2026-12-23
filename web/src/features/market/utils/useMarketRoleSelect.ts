import { computed, nextTick, ref, watch, type Ref } from 'vue'
import type { SkillRelationships } from '@/api/types/responses'
import { useDebouncedSearch } from '@/shared/utils/useDebouncedSearch'
import { filterRadarRoles } from '@/features/market/utils/skillRadar'

export function useMarketRoleSelect(
  roles: () => SkillRelationships['roles'],
  select: (value: string) => void,
  input: Readonly<Ref<HTMLInputElement | null>>,
  listId: string,
) {
  const open = ref(false)
  const query = ref<string | null>(null)
  const active = ref(-1)
  const { appliedQuery, flush } = useDebouncedSearch(query)
  const matches = computed(() => filterRadarRoles(roles(), appliedQuery.value ?? ''))
  watch(appliedQuery, (value) => {
    active.value = value && matches.value.length ? 0 : -1
  }, { flush: 'sync' })

  function openList(event: FocusEvent | MouseEvent) {
    open.value = true
    const input = event.currentTarget as HTMLInputElement
    if (query.value === null) input.select()
  }

  function updateQuery(event: Event) {
    open.value = true
    active.value = -1
    query.value = (event.target as HTMLInputElement).value
  }

  function closeList() {
    open.value = false
    query.value = null
    active.value = -1
  }

  function closeOnFocusOut(event: FocusEvent) {
    const control = event.currentTarget as HTMLElement
    if (!control.contains(event.relatedTarget as Node | null)) closeList()
  }

  function clearSearch() {
    input.value?.focus()
    open.value = true
    query.value = ''
    active.value = -1
  }

  function selectRole(value: string) {
    select(value)
    closeList()
  }

  async function moveActive(event: KeyboardEvent, direction: number) {
    event.preventDefault()
    open.value = true
    const pending = appliedQuery.value !== query.value
    flush()
    if (pending) active.value = -1
    if (!matches.value.length) return
    const last = matches.value.length - 1
    active.value = active.value < 0 && direction < 0
      ? last
      : Math.max(0, Math.min(last, active.value + direction))
    await nextTick()
    document.getElementById(`${listId}-${active.value}`)?.scrollIntoView?.({ block: 'nearest' })
  }

  function acceptActive(event: KeyboardEvent) {
    if (!open.value || event.isComposing) return
    flush()
    const match = matches.value[active.value]
    if (!match) return
    event.preventDefault()
    selectRole(match.value)
  }

  return { open, query, active, matches, openList, updateQuery, closeList, closeOnFocusOut, clearSearch, selectRole, moveActive, acceptActive }
}
