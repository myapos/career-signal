import type { Ref } from 'vue'

export function useDialogBackdrop(dialog: Ref<HTMLDialogElement | undefined>) {
  let pointerStartedOnBackdrop = false

  function isBackdrop(event: MouseEvent) {
    const element = dialog.value
    if (!element || event.target !== element) return false
    const { top, right, bottom, left } = element.getBoundingClientRect()
    return event.clientX < left || event.clientX >= right
      || event.clientY < top || event.clientY >= bottom
  }

  function rememberBackdrop(event: PointerEvent) {
    pointerStartedOnBackdrop = isBackdrop(event)
  }

  function forgetBackdrop() {
    pointerStartedOnBackdrop = false
  }

  function closeFromBackdrop(event: MouseEvent) {
    const shouldClose = pointerStartedOnBackdrop && isBackdrop(event)
    pointerStartedOnBackdrop = false
    if (shouldClose) dialog.value?.close()
  }

  return { rememberBackdrop, forgetBackdrop, closeFromBackdrop }
}
