<script setup lang="ts">
import { useTemplateRef } from 'vue'
import { X } from '@lucide/vue'
import IconButton from '@/shared/IconButton.vue'
import MarketRoleSelect from '@/features/market/MarketRoleSelect.vue'
import { useHorizontalDragScroll } from '@/shared/utils/useHorizontalDragScroll'
import { useSkillRelationships } from '@/features/market/utils/useSkillRelationships'
import type { SkillRelationships } from '@/api/types/responses'
import ChartReadingGuide from '@/features/market/ChartReadingGuide.vue'
import MarketSkillRadar from '@/features/market/MarketSkillRadar.vue'
import { skillJobsUrl } from '@/features/market/utils/skillRelationships'

const props = defineProps<{ data: SkillRelationships }>()
const {
  skillCoverage, skillShare, heatmapRoles, heatmapSkills, pickedRoles, selectedHeatmapRole,
  selectHeatmapRole, removeHeatmapRole, tiles, edges, nodes, lines,
} = useSkillRelationships(() => props.data, useTemplateRef<HTMLTableElement>('heatmapTable'))
const { dragging, startDrag, moveDrag, endDrag, preventDragClick } = useHorizontalDragScroll()
</script>

<template>
  <div class="skill-charts">
    <p>
      {{ data.matched_jobs.toLocaleString() }} of {{ data.sample.toLocaleString() }}
      current jobs mention a tracked skill.
      {{ data.covered_jobs.toLocaleString() }} have a usable description.
    </p>
    <p v-if="!data.skills.length">These charts need current jobs with tracked skill mentions.</p>
    <template v-else>
      <details class="disclosure-reveal">
        <summary>Skill co-occurrence graph</summary>
        <p v-if="edges.length === 1">One skill pair appears in the current snapshot.</p>
        <ChartReadingGuide>
          <p>A line connects two skills that show up in the same listing. For example,
            a job titled “.NET Developer with Azure” adds one job to the .NET + Azure pair.
            Each job counts once per pair. We check the title and any usable description.</p>
          <p>A bigger circle means the skill appears in more jobs. A thicker line
            means the two skills appear together in more jobs. The chart shows up to
            20 pairs. Click a pair in the table to see the jobs behind its count.</p>
        </ChartReadingGuide>
        <p v-if="!lines.length">No current listings mention a pair of tracked skills.</p>
        <template v-else>
          <svg viewBox="0 0 480 290" role="img" aria-label="Skill co-occurrence graph">
            <line v-for="line in lines" :key="line.first + line.second"
              :x1="line.start.x" :y1="line.start.y" :x2="line.end.x" :y2="line.end.y"
              :stroke-width="line.width">
              <title>{{ line.first }} + {{ line.second }} · {{ line.jobs }} jobs</title>
            </line>
            <g v-for="node in nodes.values()" :key="node.label">
              <circle :cx="node.x" :cy="node.y" :r="node.radius" />
              <text :x="node.x" :y="node.y - 22" text-anchor="middle">{{ node.label }}</text>
            </g>
          </svg>
          <table aria-label="Skill pair counts">
            <thead><tr><th scope="col">Skill pair</th><th scope="col">Jobs</th></tr></thead>
            <tbody><tr v-for="edge in edges" :key="edge.first + edge.second">
              <th scope="row"><a :href="skillJobsUrl({ skill: edge.first, skill_with: edge.second })">
                {{ edge.first }} + {{ edge.second }}
              </a></th>
              <td>{{ edge.jobs.toLocaleString() }}</td>
            </tr></tbody>
          </table>
        </template>
      </details>

      <details class="disclosure-reveal">
        <summary>Skill treemap</summary>
        <ChartReadingGuide>
          <p>Tiles group tracked skills by technology category. Larger tiles represent
            more jobs mentioning that skill. A job that mentions several skills
            contributes to several tiles. Use the table for exact counts.</p>
        </ChartReadingGuide>
        <svg viewBox="0 0 480 260" role="img" aria-label="Skill demand by category">
          <g v-for="group in tiles.children" :key="group.data.label">
            <rect class="group" :x="group.x0" :y="group.y0" :width="group.x1 - group.x0" :height="group.y1 - group.y0" />
            <text v-if="group.x1 - group.x0 > group.data.label.length * 7" :x="group.x0 + 4" :y="group.y0 + 13">{{ group.data.label }}</text>
            <g v-for="tile in group.leaves()" :key="tile.data.label">
              <title>{{ tile.data.label }} · {{ tile.data.jobs }} jobs</title>
              <rect class="tile" :x="tile.x0" :y="tile.y0" :width="tile.x1 - tile.x0" :height="tile.y1 - tile.y0" />
              <text v-if="tile.x1 - tile.x0 > tile.data.label.length * 7 + 4 && tile.y1 - tile.y0 > 18"
                :x="tile.x0 + 4" :y="tile.y0 + 14">{{ tile.data.label }}</text>
            </g>
          </g>
        </svg>
        <table aria-label="Skill counts by category">
          <thead><tr><th scope="col">Category</th><th scope="col">Skill</th><th scope="col">Jobs</th></tr></thead>
          <tbody v-for="group in tiles.children" :key="group.data.label">
            <tr v-for="tile in group.leaves()" :key="tile.data.label">
              <td>{{ group.data.label }}</td>
              <th scope="row"><a :href="skillJobsUrl({ skill: tile.data.label })">{{ tile.data.label }}</a></th>
              <td>{{ tile.data.jobs?.toLocaleString() }}</td>
            </tr>
          </tbody>
        </table>
      </details>

      <details class="disclosure-reveal">
        <summary>Role-by-skill heatmap</summary>
        <ChartReadingGuide>
          <p>Each row groups related job titles. If 3 of 8 listings with usable descriptions mention
            FastAPI, the cell shows 38%. Listings without usable descriptions are excluded from the
            percentage. Hover over a cell for the counts, or select a linked percentage to open the matching jobs.</p>
          <p>The heatmap starts with the 10 role groups with the most usable descriptions and keeps rows
            in alphabetical order. Use Find or add a role to search all available role groups. Selecting one
            adds it if needed, scrolls to its row, and highlights it. Click the X beside a selected role
            to remove its row. You can add it back through search.</p>
          <p>Scroll within the table to see more roles. To see more skills, drag sideways, swipe on a
            touchscreen, or focus the table and use the arrow keys.</p>
        </ChartReadingGuide>
        <p v-if="!data.roles.length">No current roles have both usable descriptions and tracked skill mentions.</p>
        <div v-else class="heatmap-role-controls">
          <MarketRoleSelect :roles="data.roles" label="Find or add a role"
            clear-label="Clear heatmap role search"
            @select="selectHeatmapRole" />
          <ul v-if="pickedRoles.length" class="added-roles" aria-label="Selected heatmap roles">
            <li v-for="role in pickedRoles" :key="role.value">
              {{ role.label }}
              <IconButton class="remove-role" :icon="X" :label="`Remove ${role.label} from heatmap`" plain
                @click="removeHeatmapRole(role.value)" />
            </li>
          </ul>
        </div>
        <div v-if="heatmapRoles.length" class="heatmap" :class="{ dragging }" tabindex="0" role="region"
          aria-label="Scrollable role-by-skill heatmap"
          @pointerdown="startDrag" @pointermove="moveDrag" @pointerup="endDrag"
          @pointerleave="endDrag" @pointercancel="endDrag" @lostpointercapture="endDrag"
          @click.capture="preventDragClick" @dragstart.prevent>
          <table ref="heatmapTable" aria-label="Share of jobs mentioning each skill by role">
            <thead><tr>
              <th scope="col">Role and description coverage</th>
              <th v-for="skill in heatmapSkills" :key="skill.label" scope="col">{{ skill.label }}</th>
            </tr></thead>
            <tbody><tr v-for="role in heatmapRoles" :key="role.value" tabindex="-1"
              :class="{ 'selected-role': role.value === selectedHeatmapRole }">
              <th scope="row">
                <a :href="skillJobsUrl({ role_family: role.value })">{{ role.label }}</a>
                <div>{{ role.covered_jobs }} of {{ role.jobs }} listings with descriptions</div>
              </th>
              <td v-for="skill in heatmapSkills" :key="skill.label"
                :title="skillCoverage(role, skill.label)">
                <a v-if="role.skills[skill.label]"
                  :href="skillJobsUrl({ role_family: role.value, skill: skill.label })"
                  :aria-label="`${role.label}, ${skillCoverage(role, skill.label)} View matching jobs.`"
                  :style="{ '--share': skillShare(role, skill.label) }">
                  {{ (skillShare(role, skill.label)).toLocaleString(undefined, { style: 'percent' }) }}
                </a>
                <span v-else>0%</span>
              </td>
            </tr></tbody>
          </table>
        </div>
      </details>

      <MarketSkillRadar :roles="data.roles" :skill_catalog="data.skill_catalog" />
    </template>
  </div>
</template>

<style scoped>
.skill-charts { margin-block-start: 1.5rem; }
.skill-charts > details { border-block-start: 1px solid var(--border); padding-block: .8rem; }
.skill-charts > details > :deep(summary) { font-weight: 650; }
svg { display: block; width: min(100%, 30rem); margin-inline: auto; }
line, .group { stroke: var(--border); }
.group { fill: none; }
circle, .tile { fill: var(--accent); opacity: .65; }
text { fill: var(--text); font-size: 12px; }
.tile + text { fill: var(--button-text); }
table { width: 100%; border-collapse: collapse; }
th, td { padding: .45rem; border-bottom: 1px solid var(--border); text-align: start; }
.heatmap-role-controls { margin-block-end: .75rem; }
.added-roles { display: flex; flex-wrap: wrap; gap: .5rem; list-style: none; margin: 0; padding: 0; }
.added-roles li {
  display: inline-flex;
  align-items: center;
  gap: .25rem;
  padding-inline-start: .55rem;
  border: 1px solid var(--border);
  border-radius: .35rem;
}
.added-roles :deep(.icon-button.remove-role) { border-color: transparent; }
.added-roles :deep(.icon-button.remove-role:enabled:hover) { box-shadow: none; }
.heatmap {
  isolation: isolate;
  max-width: 100%;
  max-block-size: 65vh;
  overflow: auto;
}
.heatmap table { border-collapse: separate; border-spacing: 0; }
.heatmap thead th {
  position: sticky;
  inset-block-start: 0;
  background: var(--surface);
  z-index: 2;
}
.heatmap th:first-child {
  min-width: 9rem;
  position: sticky;
  inset-inline-start: 0;
  background: var(--surface);
  z-index: 1;
}
@media (pointer: fine) {
  .heatmap { cursor: grab; user-select: none; }
  .heatmap.dragging, .heatmap.dragging a { cursor: grabbing; }
}
.heatmap thead th:first-child { z-index: 3; }
.heatmap th:not(:first-child), .heatmap td {
  text-align: center;
  white-space: nowrap;
}
.heatmap td { font-variant-numeric: tabular-nums; }
.heatmap .selected-role > * {
  background: color-mix(in srgb, var(--accent) 12%, var(--surface));
}
.heatmap .selected-role > th {
  border-inline-start: 3px solid var(--accent);
}
.heatmap td a {
  display: block;
  padding: .4rem;
  background: color-mix(in srgb, var(--accent) calc(var(--share) * 22%), transparent);
}
</style>
