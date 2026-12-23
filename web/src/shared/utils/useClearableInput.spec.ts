// @vitest-environment jsdom
import { ref, shallowRef } from 'vue'
import { describe, expect, it } from 'vitest'
import { useClearableInput } from '@/shared/utils/useClearableInput'

describe('clearable input state', () => {
  it('should clear and refocus the field for pointer and keyboard activation', () => {
    const field = document.createElement('input')
    document.body.append(field)
    try {
      const value = ref('Python')
      const control = useClearableInput(value, shallowRef(field))
      control.clear(new MouseEvent('click', { detail: 1 }))
      expect(value.value).toBe('')
      expect(control.clearedWithPointer.value).toBe(true)
      expect(document.activeElement).toBe(field)
      value.value = 'SQL'
      control.clear(new MouseEvent('click'))
      expect(value.value).toBe('')
      expect(control.clearedWithPointer.value).toBe(false)
    } finally {
      field.remove()
    }
  })
})
