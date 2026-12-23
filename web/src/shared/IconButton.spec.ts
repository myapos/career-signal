// @vitest-environment jsdom
import { createApp, h, nextTick } from 'vue'
import { describe, expect, it } from 'vitest'
import IconButton from '@/shared/IconButton.vue'

describe('icon button tooltip', () => {
  it('should open on tap and close on another tap or an outside press', async () => {
    const host = document.createElement('div')
    document.body.append(host)
    const app = createApp({
      render: () => h(IconButton, {
        icon: () => h('svg'),
        label: 'Company name help',
        tapTooltip: true,
      }),
    })
    app.mount(host)

    try {
      const button = host.querySelector('button')!
      button.click()
      await nextTick()
      expect(host.querySelector('.tooltip-open')?.textContent).toBe('Company name help')

      button.click()
      await nextTick()
      expect(host.querySelector('.tooltip-open')).toBeNull()

      button.click()
      await nextTick()
      document.body.dispatchEvent(new Event('pointerdown', { bubbles: true }))
      await nextTick()
      expect(host.querySelector('.tooltip-open')).toBeNull()

      button.focus()
      button.click()
      await nextTick()
      expect(host.querySelector('.tooltip-open')).not.toBeNull()
      button.blur()
      await nextTick()
      expect(host.querySelector('.tooltip-open')).toBeNull()
    } finally {
      app.unmount()
      host.remove()
    }
  })
})
