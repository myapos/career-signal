import { ref } from 'vue'

export function useHorizontalDragScroll() {
  const dragging = ref(false)
  let dragStart: { pointerId: number; x: number; scrollLeft: number } | undefined
  let suppressDragClick = false

  function startDrag(event: PointerEvent) {
    if (event.button !== 0) return
    suppressDragClick = false
    if (event.pointerType !== 'mouse') return
    const region = event.currentTarget as HTMLElement
    if (region.scrollWidth <= region.clientWidth) return
    dragStart = { pointerId: event.pointerId, x: event.clientX, scrollLeft: region.scrollLeft }
  }

  function moveDrag(event: PointerEvent) {
    if (!dragStart || event.pointerId !== dragStart.pointerId) return
    const distance = event.clientX - dragStart.x
    const region = event.currentTarget as HTMLElement
    if (!dragging.value) {
      if (Math.abs(distance) < 6) return
      region.setPointerCapture(event.pointerId)
      dragging.value = true
      suppressDragClick = true
    }
    event.preventDefault()
    region.scrollLeft = dragStart.scrollLeft - distance
  }

  function endDrag(event: PointerEvent) {
    if (event.pointerId !== dragStart?.pointerId) return
    dragStart = undefined
    dragging.value = false
  }

  function preventDragClick(event: MouseEvent) {
    if (!suppressDragClick || event.detail === 0) return
    suppressDragClick = false
    event.preventDefault()
    event.stopPropagation()
  }

  return { dragging, startDrag, moveDrag, endDrag, preventDragClick }
}
