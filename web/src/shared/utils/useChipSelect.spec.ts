// @vitest-environment jsdom
import { createApp, h, nextTick, ref, shallowReactive } from 'vue'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { useChipSelect } from '@/shared/utils/useChipSelect'

describe('useChipSelect', () => {
  const host = document.createElement('div')
  let app: ReturnType<typeof createApp>
  afterEach(() => {
    app.unmount()
    host.remove()
  })

  function setup<T extends string | { value: string; label: string }>(options: T[]) {
    const props = shallowReactive({ options, selected: [] as T[], loading: false, limit: 3 })
    const query = ref('')
    const select = vi.fn<(item: T) => void>()
    let picker!: ReturnType<typeof useChipSelect<T>>
    document.body.append(host)
    app = createApp({
      setup() {
        picker = useChipSelect<T>(props, query, select, 'choices')
        return () => h('input', { ref: 'input', value: query.value })
      },
    })
    app.mount(host)
    const enter = () => picker.accept(new KeyboardEvent('keydown', { key: 'Enter' }))
    return { picker, props, select, query, enter }
  }

  it('should match trimmed labels and reject duplicate keys and excess selections', async () => {
    const data = { value: 'data', label: 'Data Engineer' }
    const other = { value: 'platform', label: 'Platform Engineer' }
    const { picker, props, select, query, enter } = setup([data, other])
    picker.search('  data ENGINEER ')
    await enter()
    expect(select).toHaveBeenCalledWith(data)
    expect(query.value).toBe('')
    expect(picker.open.value).toBe(false)
    props.selected = [{ ...data, label: 'Data' }]
    picker.choose(data)
    props.limit = 1
    expect(picker.full.value).toBe(true)
    picker.choose(other)
    expect(select).toHaveBeenCalledTimes(1)
  })

  it('should reset invalid input and clamp navigation when results change', async () => {
    const { picker, props, select, enter } = setup(['Java', 'JavaScript'])
    picker.search('jav')
    await enter()
    expect(picker.invalid.value).toBe(true)
    picker.search('ja')
    expect(picker.invalid.value).toBe(false)
    await picker.move(-1)
    await picker.move(1)
    expect(picker.active.value).toBe(1)
    props.options = ['Java']
    await nextTick()
    expect(picker.active.value).toBe(-1)
    await enter()
    expect(select).toHaveBeenCalledWith('Java')
  })

  it('should ignore composition and closed searches', async () => {
    const { picker, select, enter } = setup(['SQL'])
    picker.search('sq')
    await picker.accept(new KeyboardEvent('keydown', { key: 'Enter', isComposing: true }))
    picker.close()
    await enter()
    expect(select).not.toHaveBeenCalled()
  })

  it('should select a single incoming match once after Enter during loading', async () => {
    const { picker, props, select, enter } = setup<string>([])
    props.loading = true
    picker.search('py')
    await enter()
    expect(select).not.toHaveBeenCalled()
    props.options = ['Python']
    props.loading = false
    await nextTick()
    expect(select).toHaveBeenCalledWith('Python')
    expect(picker.open.value).toBe(false)
    props.loading = true
    await nextTick()
    props.loading = false
    await nextTick()
    expect(select).toHaveBeenCalledTimes(1)
  })

  it.each(['edit', 'close', 'navigate', 'multiple results', 'empty results'])(
    'should cancel pending selection on %s',
    async (action) => {
      const { picker, props, select, enter } = setup<string>([])
      props.loading = true
      picker.search('ja')
      await enter()
      if (action === 'edit') picker.search('java')
      if (action === 'close') picker.close()
      if (action === 'navigate') await picker.move(1)
      props.options = ['Java']
      if (action === 'multiple results') props.options = ['Java', 'JavaScript']
      if (action === 'empty results') props.options = []
      props.loading = false
      await nextTick()
      expect(select).not.toHaveBeenCalled()
    },
  )
})
