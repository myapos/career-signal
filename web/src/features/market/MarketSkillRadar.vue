<script setup lang="ts">
import { useSkillRadar } from '@/features/market/utils/useSkillRadar'
import ChartReadingGuide from '@/features/market/ChartReadingGuide.vue'
import MarketRoleSelect from '@/features/market/MarketRoleSelect.vue'
import type { SkillRelationships } from '@/api/types/responses'
import { skillJobsUrl } from '@/features/market/utils/skillRelationships'

const props = defineProps<Pick<SkillRelationships, 'roles' | 'skill_catalog'>>()
const { selectedRole, candidateSkills, skillSearch, role, comparison, selectedRoleSkillCount, checklist, radar } = useSkillRadar(() => props)
</script>

<template>
  <details v-if="role" class="disclosure-reveal">
    <summary>Candidate skill radar</summary>
    <ChartReadingGuide>
      <p>Use Search skills to find skills you already have, then check them under Your skills.
        Your choices carry over when you search for another skill or switch role groups.
        Uncheck a skill to remove it from your selection.</p>
      <p>Choose a Role group to compare your skills with current job listings. A circle farther from the
        center means more of that role’s listings with usable descriptions mention the skill.
        A square on the outer ring means you checked that skill.</p>
      <p>The radar shows up to eight skills. The table shows every tracked skill found for the role,
        how many listings mention it, and whether you selected it. Select a skill in the table to open
        the matching jobs. Your choices reset when you leave Market or reload.</p>
    </ChartReadingGuide>
    <fieldset>
      <legend>Your skills</legend>
      <label class="skill-search">
        Search skills
        <input v-model="skillSearch" type="search" />
      </label>
      <p v-if="candidateSkills.length">Selected skills: {{ candidateSkills.join(', ') }}</p>
      <div v-if="checklist.length" class="skill-options">
        <label v-for="label in checklist" :key="label">
          <input v-model="candidateSkills" type="checkbox" :value="label" />
          {{ label }}
        </label>
      </div>
      <p v-else>No skills match your search.</p>
    </fieldset>
    <MarketRoleSelect :roles="roles" :selected="role" @select="selectedRole = $event" />
    <p aria-live="polite">{{ selectedRoleSkillCount }} of {{ comparison.length }} tracked skills for this role match your selection.</p>
    <p>{{ role.covered_jobs.toLocaleString() }} of {{ role.jobs.toLocaleString() }} listings have usable descriptions.</p>
    <svg viewBox="0 0 480 290" role="img" aria-label="Role demand and temporary candidate skills">
      <circle v-for="radius in [25, 50, 75, 100]" :key="radius" class="grid" cx="240" cy="145" :r="radius" />
      <line v-for="axis in radar.axes" :key="axis.label" class="grid" x1="240" y1="145" :x2="axis.end.x" :y2="axis.end.y" />
      <polygon v-if="radar.axes.length >= 3" class="demand" :points="radar.demandShape" />
      <polygon v-if="radar.axes.length >= 3 && candidateSkills.length" class="candidate" :points="radar.candidateShape" />
      <g v-for="axis in radar.axes" :key="axis.label">
        <circle class="demand" :cx="axis.demandPoint.x" :cy="axis.demandPoint.y" r="5" />
        <rect class="candidate" :x="axis.candidatePoint.x - 4" :y="axis.candidatePoint.y - 4" width="8" height="8" />
        <text :x="axis.caption.x" :y="axis.caption.y" text-anchor="middle">{{ axis.label }}</text>
      </g>
    </svg>
    <ul class="legend"><li>● Role demand</li><li>□ Candidate selection</li></ul>
    <table aria-label="Candidate skill comparison">
      <thead><tr><th scope="col">Skill</th><th scope="col">Role demand</th><th scope="col">Candidate</th></tr></thead>
      <tbody><tr v-for="axis in comparison" :key="axis.label">
        <th scope="row">
          <a :href="skillJobsUrl({ role_family: role.value, skill: axis.label })">{{ axis.label }}</a>
        </th>
        <td>{{ axis.jobs.toLocaleString() }} of {{ role.covered_jobs.toLocaleString() }} ({{ axis.demand.toLocaleString(undefined, { style: 'percent' }) }})</td>
        <td>{{ axis.hasSkill ? 'Selected' : 'Unselected' }}</td>
      </tr></tbody>
    </table>
  </details>
</template>

<style scoped>
fieldset { min-width: 0; margin-block: 1rem; border: 1px solid var(--border); }
.skill-search { display: grid; gap: .25rem; margin-bottom: .65rem; }
.skill-options { display: flex; flex-wrap: wrap; gap: .5rem 1rem; max-height: 12rem; overflow: auto; }
.skill-options label, .legend li { display: inline-flex; gap: .25rem; align-items: center; }
svg { display: block; width: min(100%, 30rem); margin-inline: auto; }
.grid { stroke: var(--border); fill: none; }
.demand { stroke: var(--accent); fill: var(--accent); }
polygon.demand { fill-opacity: .18; }
.candidate { fill: none; stroke: var(--text); stroke-width: 1.5; stroke-dasharray: 4 2; }
rect.candidate { stroke-dasharray: none; }
text { fill: var(--text); font-size: 13px; }
.legend { display: flex; flex-wrap: wrap; gap: 1rem; justify-content: center; padding: 0; }
table { width: 100%; border-collapse: collapse; }
th, td { padding: .45rem; border-bottom: 1px solid var(--border); text-align: start; }
</style>
