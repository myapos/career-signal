// @vitest-environment jsdom
import { describe, expect, it } from 'vitest'
import { useHorizontalDragScroll } from '@/shared/utils/useHorizontalDragScroll'

describe('horizontal drag scrolling', () => {
  it('should wait for mouse movement, ignore other pointers and leave keyboard clicks alone', () => {
    const scroll = useHorizontalDragScroll()
    const region = Object.assign(document.createElement('div'), { setPointerCapture() {} })
    Object.defineProperties(region, { scrollWidth: { value: 500 }, clientWidth: { value: 200 } })
    function pointer(clientX: number, pointerId = 1, pointerType = 'mouse') {
      return Object.defineProperties(new MouseEvent('pointermove', { clientX, cancelable: true }), {
        currentTarget: { value: region }, pointerId: { value: pointerId }, pointerType: { value: pointerType },
      }) as PointerEvent
    }
    scroll.startDrag(pointer(100, 1, 'touch'))
    scroll.moveDrag(pointer(60))
    expect(region.scrollLeft).toBe(0)
    scroll.startDrag(pointer(100))
    scroll.moveDrag(pointer(60, 2))
    scroll.moveDrag(pointer(96))
    expect(scroll.dragging.value).toBe(false)
    scroll.moveDrag(pointer(60))
    expect(region.scrollLeft).toBe(40)
    scroll.endDrag(pointer(60))
    expect(scroll.dragging.value).toBe(false)
    const keyboardClick = new MouseEvent('click', { cancelable: true })
    const mouseClick = new MouseEvent('click', { cancelable: true, detail: 1 })
    scroll.preventDragClick(keyboardClick)
    scroll.preventDragClick(mouseClick)
    expect(keyboardClick.defaultPrevented).toBe(false)
    expect(mouseClick.defaultPrevented).toBe(true)
  })
})
