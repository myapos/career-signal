import { ref, type Ref } from 'vue'

export function useClearableInput(value: Ref<string>, input: Readonly<Ref<HTMLInputElement | null>>) {
  const clearedWithPointer = ref(false)

  function clear(event: MouseEvent) {
    clearedWithPointer.value = event.detail > 0
    value.value = ''
    input.value?.focus()
  }

  return { clearedWithPointer, clear }
}
