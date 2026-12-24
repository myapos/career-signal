import { computed, ref, watch, type MaybeRefOrGetter, toValue } from 'vue'
import type { CandidateCareerPath } from '@/features/candidate/types/careerGuidance'
import { careerActionPlan } from '@/features/candidate/utils/careerActionPlan'

export function useCareerRoadmap(path: MaybeRefOrGetter<CandidateCareerPath>) {
  const selectedSkills = ref<string[]>([])
  const plan = computed(() => careerActionPlan(toValue(path)))
  const choices = computed(() => new Set(plan.value.priorities.map((skill) => skill.label)))

  watch(choices, (available) => {
    selectedSkills.value = selectedSkills.value.filter((skill) => available.has(skill))
  }, { flush: 'sync' })

  function toggleSkill(label: string) {
    if (selectedSkills.value.includes(label)) {
      selectedSkills.value = selectedSkills.value.filter((skill) => skill !== label)
    } else if (choices.value.has(label)) {
      selectedSkills.value = [...selectedSkills.value, label]
    }
  }

  function moveSkill(label: string, direction: -1 | 1) {
    const index = selectedSkills.value.indexOf(label)
    const target = index + direction
    if (index < 0 || target < 0 || target >= selectedSkills.value.length) return
    const reordered = [...selectedSkills.value]
    ;[reordered[index], reordered[target]] = [reordered[target]!, reordered[index]!]
    selectedSkills.value = reordered
  }

  return { selectedSkills, plan, toggleSkill, moveSkill }
}
