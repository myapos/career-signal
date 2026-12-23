import { ref } from 'vue'

export function useIconTooltip(hidden: () => boolean | undefined, opened = () => false) {
  const dismissed = ref(false)

  function dismiss(event: KeyboardEvent) {
    if (hidden()) return
    const button = event.currentTarget as HTMLButtonElement
    if (dismissed.value || (!opened() && !button.matches(':focus-visible, :hover'))) return
    dismissed.value = true
    event.stopPropagation()
    event.preventDefault()
  }
  return { dismissed, dismiss }
}
