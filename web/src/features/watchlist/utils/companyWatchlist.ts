import { readonly, ref } from 'vue'

const storageKey = 'careersignal.company-watchlist'
const companies = ref<string[]>([])
const storageError = ref('')

export function companyKey(company: string) {
  return company.trim().toLowerCase()
}

function readCompanies(): string[] {
  const saved: unknown = JSON.parse(localStorage.getItem(storageKey) ?? '[]')
  if (!Array.isArray(saved)) return []
  const unique = new Map<string, string>()
  for (const company of saved) {
    if (typeof company !== 'string' || !companyKey(company)) continue
    const key = companyKey(company)
    if (!unique.has(key)) unique.set(key, company.trim())
  }
  return [...unique.values()]
}

function loadCompanies() {
  try {
    companies.value = readCompanies()
    storageError.value = ''
  } catch {
    storageError.value = 'Saved companies could not be loaded from this browser.'
  }
}

function isSaved(company: string) {
  return companies.value.some((saved) => companyKey(saved) === companyKey(company))
}

function setSaved(company: string, saved: boolean) {
  const key = companyKey(company)
  if (!key) return false
  try {
    const next = readCompanies().filter((entry) => companyKey(entry) !== key)
    if (saved) next.push(company.trim())
    localStorage.setItem(storageKey, JSON.stringify(next))
    companies.value = next
    storageError.value = ''
    return true
  } catch {
    storageError.value = 'The watchlist change could not be saved in this browser.'
    return false
  }
}

loadCompanies()
window.addEventListener('pageshow', loadCompanies)
window.addEventListener('storage', (event) => {
  if (event.key === storageKey || event.key === null) loadCompanies()
})

export const companyWatchlist = {
  companies: readonly(companies),
  storageError: readonly(storageError),
  isSaved,
  setSaved,
}
