// @vitest-environment jsdom
import { ref } from 'vue'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { useDialogBackdrop } from '@/shared/utils/useDialogBackdrop'

describe('job detail backdrop', () => {
  afterEach(() => vi.restoreAllMocks())

  it('should close only when both pointer events occur outside the dialog bounds', () => {
    const dialog = document.createElement('dialog')
    vi.spyOn(dialog, 'getBoundingClientRect').mockReturnValue(new DOMRect(10, 10, 100, 100))
    const close = vi.fn()
    dialog.close = close
    const backdrop = useDialogBackdrop(ref(dialog))
    dialog.addEventListener('pointerdown', backdrop.rememberBackdrop)
    dialog.addEventListener('pointercancel', backdrop.forgetBackdrop)
    dialog.addEventListener('click', backdrop.closeFromBackdrop)
    dialog.dispatchEvent(new MouseEvent('pointerdown', { clientX: 20, clientY: 20 }))
    dialog.click()
    expect(close).not.toHaveBeenCalled()
    dialog.dispatchEvent(new MouseEvent('pointerdown'))
    dialog.dispatchEvent(new Event('pointercancel'))
    dialog.click()
    expect(close).not.toHaveBeenCalled()
    dialog.dispatchEvent(new MouseEvent('pointerdown'))
    dialog.click()
    expect(close).toHaveBeenCalledOnce()
  })
})
