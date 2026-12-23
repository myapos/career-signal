import { ref, watch, type Ref } from 'vue'
import { useIconTooltip } from '@/shared/utils/useIconTooltip'

export function useTooltipControl(
  options: () => { hideTooltip?: boolean; tapTooltip?: boolean },
  control: Readonly<Ref<HTMLElement | undefined>>,
) {
  const tooltipOpen = ref(false)
  const { dismissed, dismiss } = useIconTooltip(() => options().hideTooltip, () => tooltipOpen.value)

  function toggleTooltip() {
    if (!options().tapTooltip || options().hideTooltip) return
    tooltipOpen.value = !tooltipOpen.value
    dismissed.value = !tooltipOpen.value
  }

  watch(tooltipOpen, (open, _, onCleanup) => {
    if (!open) return

    function closeOutside(event: PointerEvent) {
      if (control.value && !event.composedPath().includes(control.value)) {
        tooltipOpen.value = false
        dismissed.value = true
      }
    }

    document.addEventListener('pointerdown', closeOutside)
    onCleanup(() => document.removeEventListener('pointerdown', closeOutside))
  })

  function dismissTooltip(event: KeyboardEvent) {
    dismiss(event)
    tooltipOpen.value = false
  }

  function closeOnBlur() {
    tooltipOpen.value = false
    dismissed.value = false
  }

  return { tooltipOpen, dismissed, toggleTooltip, dismissTooltip, closeOnBlur }
}
