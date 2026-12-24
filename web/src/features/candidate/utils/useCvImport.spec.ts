// @vitest-environment jsdom
import { effectScope } from 'vue'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { useCvImport } from '@/features/candidate/utils/useCvImport'

describe('useCvImport', () => {
  const file = new File(['demo'], 'demo.pdf')
  function setup() {
    const scope = effectScope()
    const state = scope.run(useCvImport)!
    return { state, scope }
  }

  afterEach(() => vi.unstubAllGlobals())

  it('should ignore late responses after cancellation or navigation', async () => {
    const { state, scope } = setup()
    const fetch = vi.fn().mockResolvedValue({ ok: true, json: async () => ({ skills: [] }) })
    vi.stubGlobal('fetch', fetch)
    const pending = state.preview(file, 'token')
    state.clear()
    await pending
    expect(state.suggestions.value).toBeUndefined()
    expect(fetch.mock.calls[0][1].signal.aborted).toBe(true)
    const second = state.preview(file, 'token')
    scope.stop()
    await second
    expect(state.suggestions.value).toBeUndefined()
    expect(state.busy.value).toBe(false)
  })

  it('should upload ODT files with the ODT media type', async () => {
    const { state, scope } = setup()
    const fetch = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ skills: [] })),
    )
    vi.stubGlobal('fetch', fetch)

    await state.preview(new File(['demo'], 'demo.odt'), 'token')

    expect(fetch.mock.calls[0][0]).toBe('/api/v1/candidate/cv/odt')
    expect(fetch.mock.calls[0][1].headers['Content-Type']).toBe(
      'application/vnd.oasis.opendocument.text',
    )
    scope.stop()
  })

  it('should reject oversized files and explain a server size rejection', async () => {
    const { state, scope } = setup()
    const fetch = vi.fn().mockResolvedValue(new Response('', { status: 413 }))
    vi.stubGlobal('fetch', fetch)

    await state.preview(
      new File([new Uint8Array(2 * 1024 * 1024 + 1)], 'large.odt'),
      'token',
    )
    expect(fetch).not.toHaveBeenCalled()
    expect(state.error.value).toContain('file is too large')

    await state.preview(file, 'token')
    expect(state.error.value).toContain('file is too large')
    expect(fetch).toHaveBeenCalledTimes(1)
    scope.stop()
  })

  it('should reject unsupported files and handle unreadable files without exposing errors', async () => {
    const { state, scope } = setup()
    const fetch = vi.fn().mockResolvedValue(new Response('private', { status: 422 }))
    vi.stubGlobal('fetch', fetch)
    await state.preview(new File(['demo'], 'demo.zip'), 'token')
    expect(fetch).not.toHaveBeenCalled()
    await state.preview(file, 'token')
    expect(state.error.value).toContain('selectable text')
    expect(state.error.value).not.toContain('private')
    scope.stop()
  })
})
