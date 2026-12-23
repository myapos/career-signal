// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from 'vitest'
import { useIconTooltip } from '@/shared/utils/useIconTooltip'

describe('icon tooltip', () => {
  afterEach(() => vi.restoreAllMocks())

  it('should consume Escape for a visible tooltip only once', () => {
    const button = document.createElement('button')
    vi.spyOn(button, 'matches').mockReturnValue(true)
    const tooltip = useIconTooltip(() => false)
    button.addEventListener('keydown', tooltip.dismiss)
    const escape = new KeyboardEvent('keydown', { key: 'Escape', cancelable: true })
    expect(button.dispatchEvent(escape)).toBe(false)
    expect(tooltip.dismissed.value).toBe(true)
    expect(button.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', cancelable: true }))).toBe(true)
  })

  it('should leave Escape available when the tooltip is disabled', () => {
    const tooltip = useIconTooltip(() => true)
    const button = document.createElement('button')
    button.addEventListener('keydown', tooltip.dismiss)
    expect(button.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', cancelable: true }))).toBe(true)
    expect(tooltip.dismissed.value).toBe(false)
  })
})
