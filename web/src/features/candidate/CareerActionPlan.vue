<script setup lang="ts">
import type { CandidateCareerPath } from '@/features/candidate/types/careerGuidance'
import { useCareerRoadmap } from '@/features/candidate/utils/useCareerRoadmap'
import { ArrowDown, ArrowUp, X } from '@lucide/vue'
import IconButton from '@/shared/IconButton.vue'

const props = defineProps<{ path: CandidateCareerPath; roadmapTarget?: HTMLElement | null }>()
const { selectedSkills, plan, toggleSkill, moveSkill } = useCareerRoadmap(() => props.path)
</script>

<template>
  <details class="action-plan disclosure-reveal">
    <summary>Transition and preparation ideas</summary>
    <p>These are starting points based on {{ path.covered_jobs }} current or last-successful listings with usable descriptions for {{ path.label }}. They are not a qualification assessment or an employer's interview questions.</p>
    <p v-if="path.covered_jobs < 5">This is a small sample; review the linked listings before making decisions.</p>
    <p>These roadmap choices stay on this page and are not saved to your profile.</p>
    <h4>Transition from your current skills</h4>
    <p v-if="plan.strengths.length">Your selected skills mentioned in these listings include {{ plan.strengths.map(skill => skill.label).join(', ') }}. Consider how your experience with them relates to this role.</p>
    <p v-else>No selected skills were identified in this role's available descriptions. This does not mean your other experience is irrelevant.</p>
    <template v-if="plan.priorities.length">
      <Teleport :to="roadmapTarget || 'body'" :disabled="!roadmapTarget">
      <section class="roadmap-result" :aria-label="`${path.label} transition roadmap`">
      <h4>{{ path.label }} transition roadmap</h4>
      <p v-if="!selectedSkills.length">Use the roadmap icon beside a skill to add it here.</p>
      <template v-else>
        <p>Reorder or remove skills to fit your goals. No learning duration is assumed.</p>
        <ol>
          <li v-for="(skill, index) in selectedSkills" :key="skill">
            <strong>{{ skill }}</strong>
            <IconButton :icon="ArrowUp" :label="`Move ${skill} earlier`" plain :disabled="index === 0" @click="moveSkill(skill, -1)" />
            <IconButton :icon="ArrowDown" :label="`Move ${skill} later`" plain :disabled="index === selectedSkills.length - 1" @click="moveSkill(skill, 1)" />
            <IconButton :icon="X" :label="`Remove ${skill} from roadmap`" plain @click="toggleSkill(skill)" />
            <p>Learn the fundamentals of {{ skill }}, apply them in a small project, and prepare to explain your choices and trade-offs.</p>
          </li>
        </ol>
      </template>
      <h4>Portfolio project starting point</h4>
      <p v-if="selectedSkills.length">Choose a small problem relevant to {{ path.label }} and demonstrate {{ selectedSkills.join(', ') }} where useful. Document your decisions, tests, and trade-offs; use the linked listings for context.</p>
      <p v-else>Select roadmap skills to tailor a project starting point.</p>
      <h4>Interview practice</h4>
      <ul>
        <li v-for="skill in selectedSkills" :key="skill">How would you explain a practical use of {{ skill }}, including a trade-off or limitation?</li>
        <li>Which example from your own experience would you use to show how you approach work relevant to {{ path.label }}?</li>
      </ul>
      </section>
      </Teleport>
    </template>
    <p v-else>No additional tracked skill evidence is available for learning or practice suggestions. Review the role listings directly.</p>
  </details>
  <slot :selected-skills="selectedSkills" :toggle-skill="toggleSkill" />
</template>

<style scoped>
.action-plan { margin-block: 1rem; }
.action-plan summary { cursor: pointer; font-weight: 650; }
.action-plan[open] > summary { margin-block-end: .65rem; }
.action-plan li, .roadmap-result li { margin-block: .4rem; }
.roadmap-result { margin-block-start: 1.25rem; padding-block-start: .5rem; border-block-start: 1px solid var(--border); }
</style>
