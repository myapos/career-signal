// @vitest-environment jsdom
import { createApp } from 'vue'
import { afterEach, describe, expect, it, vi } from 'vitest'
import SettingsMenu from '@/features/candidate/SettingsMenu.vue'
import * as api from '@/api/client'

describe('Settings menu', () => {
  afterEach(() => vi.restoreAllMocks())

  it('should check the current identity on opening and hide it after logout', async () => {
    const logout = vi.spyOn(api, 'postWithCsrf').mockRejectedValueOnce(new Error('Unavailable')).mockResolvedValueOnce(undefined)
    const onSignedOut = vi.fn()
    const get = vi.spyOn(api, 'get')
      .mockResolvedValueOnce({ authenticated: true, csrf_token: 'token', email: 'candidate@example.test' })
      .mockResolvedValueOnce({ authenticated: false })
    const host = document.createElement('div')
    const app = createApp(SettingsMenu, { current: true, onSignedOut })
    app.mount(host)
    try {
      expect(get).not.toHaveBeenCalled()
      expect(host.querySelector('button[aria-label="Settings"]')?.getAttribute('popovertarget')).toBe('account-settings')
      const popup = host.querySelector('#account-settings')!
      const open = () => popup.dispatchEvent(Object.assign(new Event('beforetoggle'), { newState: 'open' }))
      open()
      await vi.waitFor(() => expect(host.textContent).toContain('candidate@example.test'))
      expect(host.querySelector('a[href="/account#appearance"]')?.textContent).toContain('Appearance')
      expect(host.querySelector('a[href="/account"]')?.getAttribute('aria-current')).toBe('page')
      const button = popup.querySelector<HTMLButtonElement>('button')!
      expect(button.textContent).toContain('Sign out')
      expect(popup.querySelector('a:last-of-type')?.nextElementSibling).toBe(button)
      button.click()
      await vi.waitFor(() => expect(host.textContent).toContain('Sign-out failed'))
      expect(onSignedOut).not.toHaveBeenCalled()
      button.click()
      await vi.waitFor(() => expect(onSignedOut).toHaveBeenCalledOnce())
      expect(logout).toHaveBeenCalledWith('/auth/logout', 'token')
      expect(popup.querySelector('button')).toBeNull()
      open()
      await vi.waitFor(() => expect(host.textContent).toContain('Signed out'))
      expect(host.textContent).not.toContain('candidate@example.test')
    } finally {
      app.unmount()
    }
  })
})
