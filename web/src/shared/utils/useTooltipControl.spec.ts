// @vitest-environment jsdom
import { effectScope, nextTick, ref } from 'vue'
import { describe, expect, it } from 'vitest'
import { useTooltipControl } from '@/shared/utils/useTooltipControl'

describe('tap tooltip state', () => {
  it('should ignore presses inside, dismiss outside and remove the listener when disposed', async () => {
    const control = document.createElement('span')
    document.body.append(control)
    const scope = effectScope()
    const tooltip = scope.run(() => useTooltipControl(() => ({ tapTooltip: true }), ref(control)))!
    try {
      tooltip.toggleTooltip()
      await nextTick()
      control.dispatchEvent(new Event('pointerdown', { bubbles: true }))
      expect(tooltip.tooltipOpen.value).toBe(true)
      document.body.dispatchEvent(new Event('pointerdown', { bubbles: true }))
      expect(tooltip.tooltipOpen.value).toBe(false)
      expect(tooltip.dismissed.value).toBe(true)
      tooltip.toggleTooltip()
      await nextTick()
      scope.stop()
      document.body.dispatchEvent(new Event('pointerdown', { bubbles: true }))
      expect(tooltip.tooltipOpen.value).toBe(true)
    } finally {
      scope.stop()
      control.remove()
    }
  })
})
