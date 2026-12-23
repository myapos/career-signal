import { onMounted, onUnmounted, ref } from 'vue'

export function useTheme() {
  type Theme = 'light' | 'dark'

  const preferenceKey = 'careersignal.theme'
  const system = window.matchMedia('(prefers-color-scheme: dark)')
  let preference: Theme | undefined
  try {
    const stored = localStorage.getItem(preferenceKey)
    if (stored === 'light' || stored === 'dark') preference = stored
  } catch {
    // The toggle still works when storage is unavailable.
  }

  const theme = ref<Theme>(preference ?? (system.matches ? 'dark' : 'light'))

  function apply(value: Theme) {
    theme.value = value
    document.documentElement.dataset.theme = value
  }

  function toggle() {
    preference = theme.value === 'dark' ? 'light' : 'dark'
    apply(preference)
    try {
      localStorage.setItem(preferenceKey, preference)
    } catch {
      // Keep the selected theme for the current page.
    }
  }

  function updateSystem(event: MediaQueryListEvent) {
    if (!preference) apply(event.matches ? 'dark' : 'light')
  }

  apply(theme.value)
  onMounted(() => system.addEventListener('change', updateSystem))
  onUnmounted(() => system.removeEventListener('change', updateSystem))
  return { theme, toggle }
}
