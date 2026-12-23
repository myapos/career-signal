import { computed, nextTick, ref } from 'vue'
import { listingText } from '@/shared/utils/display'
import { companyWatchlist } from '@/features/watchlist/utils/companyWatchlist'

export function jobsLink(company: string) {
  return '/?' + new URLSearchParams({ company })
}

export function useCompanyWatchlist() {
  const { companies, storageError, setSaved } = companyWatchlist
  const sorted = computed(() => [...companies.value].sort(
    (a, b) => listingText(a).localeCompare(listingText(b)),
  ))
  const list = ref<HTMLUListElement>()
  const heading = ref<HTMLHeadingElement>()
  const announcement = ref('')

  async function remove(company: string, index: number) {
    if (!setSaved(company, false)) return
    announcement.value = `${listingText(company)} removed from your watchlist.`
    await nextTick()
    const buttons = list.value?.querySelectorAll('button')
    const next = buttons?.[index] ?? buttons?.[index - 1] ?? heading.value
    next?.focus()
  }
  return { sorted, storageError, list, heading, announcement, remove }
}
