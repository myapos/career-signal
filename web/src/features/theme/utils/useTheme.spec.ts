// @vitest-environment jsdom
import { createApp } from 'vue'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { useTheme } from '@/features/theme/utils/useTheme'

describe('theme preference', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
    localStorage.clear()
    delete document.documentElement.dataset.theme
  })

  it('should follow the system until a user chooses a theme and remove its listener on unmount', () => {
    const system = new EventTarget()
    const removeListener = vi.spyOn(system, 'removeEventListener')
    vi.stubGlobal('matchMedia', () => Object.assign(system, { matches: false }))
    let controls!: ReturnType<typeof useTheme>
    const app = createApp({
      setup() {
        controls = useTheme()
        return () => null
      },
    })
    app.mount(document.createElement('div'))
    try {
      expect(controls.theme.value).toBe('light')
      system.dispatchEvent(Object.assign(new Event('change'), { matches: true }))
      expect(document.documentElement.dataset.theme).toBe('dark')
      controls.toggle()
      expect(localStorage.getItem('careersignal.theme')).toBe('light')
      system.dispatchEvent(Object.assign(new Event('change'), { matches: true }))
      expect(controls.theme.value).toBe('light')
    } finally { app.unmount() }
    expect(removeListener).toHaveBeenCalledWith('change', expect.any(Function))
  })

  it('should use the saved theme even when the system has a different preference', () => {
    localStorage.setItem('careersignal.theme', 'dark')
    vi.stubGlobal('matchMedia', () => Object.assign(new EventTarget(), { matches: false }))
    const app = createApp({
      setup() {
        useTheme()
        return () => null
      },
    })
    app.mount(document.createElement('div'))
    try {
      expect(document.documentElement.dataset.theme).toBe('dark')
    } finally { app.unmount() }
  })
})
