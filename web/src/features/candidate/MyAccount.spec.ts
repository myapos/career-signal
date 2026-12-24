// @vitest-environment jsdom
import { createApp } from 'vue'
import { afterEach, describe, expect, it, vi } from 'vitest'
import MyAccount from '@/features/candidate/MyAccount.vue'
import * as api from '@/api/client'

describe('My Account', () => {
  const host = document.createElement('div')
  let app: ReturnType<typeof createApp>

  function mount(authenticated: boolean) {
    vi.spyOn(api, 'get').mockResolvedValue({
      enabled: true, authenticated, csrf_token: authenticated ? 'token' : null,
    })
    app = createApp(MyAccount)
    app.mount(host)
  }

  afterEach(() => {
    app.unmount()
    vi.restoreAllMocks()
  })

  it('should offer Google sign-in without loading private candidate details', async () => {
    mount(false)
    await vi.waitFor(() => expect(host.querySelector('a[href="/api/v1/auth/google"]')).toBeTruthy())
    expect(api.get).toHaveBeenCalledTimes(1)
    expect(host.querySelector('button[aria-label="Delete profile"]')).toBeNull()
  })

  it('should respect cancelled deletion and allow sign-out without deleting the profile', async () => {
    const remove = vi.spyOn(api, 'deleteWithCsrf').mockResolvedValue(undefined)
    const logout = vi.spyOn(api, 'postWithCsrf').mockResolvedValue(undefined)
    const confirm = vi.spyOn(window, 'confirm').mockReturnValue(false)
    mount(true)
    await vi.waitFor(() => expect(host.textContent).toContain('Signed in with Google'))
    expect(host.querySelector('a[href="/candidate"]')).toBeTruthy()
    host.querySelector<HTMLButtonElement>('button[aria-label="Delete profile"]')!.click()
    expect(confirm).toHaveBeenCalledOnce()
    expect(remove).not.toHaveBeenCalled()
    host.querySelector<HTMLButtonElement>('button[aria-label="Sign out"]')!.click()
    await vi.waitFor(() => expect(host.textContent).toContain('Signed out'))
    expect(logout).toHaveBeenCalledWith('/auth/logout', 'token')
  })
})
