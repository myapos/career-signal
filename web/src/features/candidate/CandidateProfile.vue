<script setup lang="ts">
import CvImport from '@/features/candidate/CvImport.vue'
import { Info, LogOut, Save } from '@lucide/vue'
import ChipSelect from '@/shared/ChipSelect.vue'
import { onMounted, watch } from 'vue'
import { useCandidateProfile } from '@/features/candidate/utils/useCandidateProfile'
import { useCandidateMatches } from '@/features/candidate/utils/useCandidateMatches'
import { useCandidateGuidance } from '@/features/candidate/utils/useCandidateGuidance'
import { useCandidateAccount } from '@/features/candidate/utils/useCandidateAccount'
import IconButton from '@/shared/IconButton.vue'
import LoadingRows from '@/shared/LoadingRows.vue'
import RetryAlert from '@/shared/RetryAlert.vue'
import { date, listingText, safeLink } from '@/shared/utils/display'

const {
  draft, loading, failed, load, selectedSkills, evidenceBySkill,
  skillCatalogLoading, skillCatalogFailed, skillSearch,
  loadSkillCatalog, selectSkill,
  skillOptions, removeSkill,
  experience, experienceYears, experienceInput, seniority, domain, goals, location,
  workPreferences, employmentPreference,
} = useCandidateProfile()
const account = useCandidateAccount({
  selectedSkills, experience, experienceYears, seniority, domain, goals,
  location, workPreferences, employmentPreference,
})
const {
  session, loading: accountLoading, loadFailed: accountLoadFailed,
  profileFailed, saving, saveFailed, saved,
  canWrite, load: loadAccount, save, signingOut, signOutFailed, logout, completed,
} = account
const { matches, matchesFailed, loadingMatches, findMatches } = useCandidateMatches(
  selectedSkills,
  workPreferences,
  seniority,
  location,
  experienceYears,
  employmentPreference,
)
const {
  roleOptions, loadingRoles, selectedRoles, roleSearch,
  roleSearchPending, roleSearchFailed,
  loadingGuidance, guidanceFailed, comparisons,
  searchRoles, addRole, removeRole, openRoleSearch, closeRoleSearch,
  comparePaths,
} = useCandidateGuidance(selectedSkills)

const emit = defineEmits<{ signedOut: [] }>()
watch(completed, (result) => {
  if (result === 'signed-out') emit('signedOut')
})

onMounted(() => {
  void load()
  void loadSkillCatalog()
  void loadAccount()
})

</script>

<template>
  <section class="panel profile" aria-label="Candidate profile and fictional editor">
    <section class="account-controls" aria-label="Profile account">
      <LoadingRows v-if="accountLoading" label="Checking sign-in…" />
      <RetryAlert
        v-else-if="accountLoadFailed"
        severity="error"
        retry-label="Retry sign-in status"
        @retry="loadAccount"
      >
        We couldn’t check whether you’re signed in.
      </RetryAlert>
      <template v-else-if="session?.authenticated">
        <div class="account-header">
          <strong>Profile details</strong>
          <IconButton
            :icon="Save"
            plain
            :label="saving ? 'Saving…' : 'Save profile'"
            :disabled="!canWrite || profileFailed || saving || signingOut"
            align="end"
            @click="save"
          />
          <IconButton
            :icon="LogOut"
            plain
            :label="signingOut ? 'Signing out…' : 'Sign out'"
            :disabled="!canWrite || saving || signingOut"
            align="end"
            @click="logout"
          />
        </div>
        <p v-if="signOutFailed" role="alert">Sign-out failed. Please try again.</p>
        <RetryAlert
          v-if="profileFailed"
          severity="error"
          retry-label="Retry profile load"
          @retry="loadAccount"
        >
          Your saved profile could not be loaded.
        </RetryAlert>
        <p v-if="saved" class="save-confirmation" role="status">
          <Info :size="18" aria-hidden="true" />
          Your profile was saved.
        </p>
        <p v-if="saveFailed" role="alert">Your profile could not be saved.</p>
      </template>
      <p v-else-if="session?.enabled">
        <a href="/account">Sign in through Settings → My Account</a> to save your profile.
        Leaving this page clears unsaved edits.
      </p>
      <p v-else-if="session">Google sign-in is unavailable. Edits are temporary.</p>
    </section>
    <p v-if="!session?.authenticated">Use fictional details while signed out.</p>
    <LoadingRows v-if="loading" label="Loading the sample CV…" />
    <RetryAlert v-if="failed" severity="error" retry-label="Retry sample CV" @retry="load">
      The sample CV could not be loaded.
    </RetryAlert>
    <template v-if="!accountLoading && !profileFailed">
      <CvImport v-if="session?.authenticated && session.csrf_token && !signingOut" v-model="selectedSkills" :token="session.csrf_token" />
      <fieldset>
        <legend>Skills in this profile</legend>
        <p>Search for a skill to add it to your profile.</p>
        <ChipSelect
          v-model="skillSearch"
          class="skill-search-control"
          title="Search available skills"
          placeholder="Type a skill, then choose a suggestion"
          clear-label="Clear skill search"
          clear-all-label="Clear all skills"
          @clear-all="selectedSkills = []"
          :selected="selectedSkills"
          :options="skillOptions"
          :loading="skillCatalogLoading"
          @select="selectSkill"
          @remove="removeSkill"
        >
          <template #status>
            <p v-if="!skillCatalogLoading && !skillCatalogFailed" role="status">No skills match your search.</p>
          </template>
        </ChipSelect>
        <LoadingRows v-if="skillCatalogLoading" label="Loading available skills…" />
        <RetryAlert
          v-if="skillCatalogFailed"
          severity="error"
          retry-label="Retry skill list"
          @retry="loadSkillCatalog"
        >
          The available skill list could not be loaded.
        </RetryAlert>
      </fieldset>
      <fieldset v-if="draft && !session?.authenticated">
        <legend>Fictional sample CV skill evidence</legend>
        <p>Select any evidence-backed skills that are accurate for your profile.</p>
        <p v-if="!evidenceBySkill.size">The sample has no recognized skills.</p>
        <ul class="evidence">
          <li v-for="[skill, mentions] in evidenceBySkill" :key="skill">
            <label><input v-model="selectedSkills" type="checkbox" :value="skill"> {{ skill }}</label>
            <ul>
              <li v-for="mention in mentions" :key="mention.line">
                Line {{ mention.line }} · {{ mention.excerpt }}
              </li>
            </ul>
          </li>
        </ul>
      </fieldset>
      <fieldset class="profile-fields">
        <legend>Candidate details</legend>
        <label>Experience <textarea v-model="experience" rows="3" maxlength="5000" /></label>
        <label>
          Whole years of experience
          <input v-model.number="experienceInput" type="number" min="0" max="60" step="1"
            placeholder="Optional">
        </label>
        <label>Career goals <textarea v-model="goals" rows="3" maxlength="5000" /></label>
        <label>
          Target seniority
          <select v-model="seniority">
            <option value="">Any level</option>
            <option value="entry">Entry level</option>
            <option value="junior">Junior</option>
            <option value="mid">Mid level</option>
            <option value="senior">Senior</option>
            <option value="lead">Lead</option>
            <option value="principal">Principal</option>
            <option value="executive">Executive</option>
          </select>
        </label>
        <label>Domain knowledge <input v-model="domain" type="text" maxlength="500"></label>
        <label>
          Eligible location
          <input v-model="location" type="text" maxlength="120" placeholder="e.g. Greece"
            aria-describedby="candidate-location-help">
          <small id="candidate-location-help">Only show jobs that list this country or region. Use the provider’s exact label, such as Germany or Europe.</small>
        </label>
        <label>
          Preferred work setup
          <select v-model="workPreferences">
            <option value="">No preference</option>
            <option value="remote">Remote</option>
            <option value="hybrid">Hybrid</option>
            <option value="onsite">On-site</option>
          </select>
        </label>
        <label>
          Filter by employment type
          <select v-model="employmentPreference">
            <option value="">No preference</option>
            <option value="full_time">Full time</option>
            <option value="part_time">Part time</option>
            <option value="contract">Contract</option>
            <option value="freelance">Freelance</option>
            <option value="internship">Internship</option>
            <option value="temporary">Temporary</option>
          </select>
          <small>When selected, only listings explicitly labeled with this type are shown.</small>
        </label>
      </fieldset>
      <section aria-labelledby="job-matches">
        <h2 id="job-matches">Job matches</h2>
        <p>Jobs are ranked by skill overlap, then work setup, target seniority, and experience relevance. Employment type filters results when selected; listings without a matching type are excluded.</p>
        <button type="button" :disabled="!selectedSkills.length || loadingMatches" @click="findMatches">
          Find matches
        </button>
        <LoadingRows v-if="loadingMatches" label="Finding matches…" />
        <RetryAlert v-if="matchesFailed" severity="error" retry-label="Retry matching" @retry="findMatches">
          Job matches could not be loaded.
        </RetryAlert>
        <p v-if="matches" role="status">
          {{ matches.length ? `Showing ${matches.length} matching jobs.` : location.trim() || employmentPreference ? 'No jobs match your selected skills and filters. Clear one or more filters to see more results.' : 'No current jobs mention your selected skills.' }}
        </p>
        <ol v-if="matches?.length" class="matches">
          <li v-for="match in matches" :key="match.id">
            <h3>{{ match.title }}{{ match.company ? ` · ${match.company}` : '' }}</h3>
            <p>
              {{ match.matched_skills.length }} of
              {{ match.matched_skills.length + match.unselected_skills.length }}
              tracked skills selected
            </p>
            <a v-if="safeLink(match.display_source_url)" :href="safeLink(match.display_source_url)" target="_blank" rel="noopener noreferrer">
              View on {{ match.attribution }}
            </a>
            <p v-if="match.work_policy_fit === 'preferred'">Matches your preferred work setup.</p>
            <p v-else-if="match.work_policy_fit === 'unspecified'">Work setup unspecified.</p>
            <p v-else-if="match.work_policy_fit === 'different'">
              Different work setup from your preference ({{ match.work_policy }}).
            </p>
            <p v-if="match.seniority_fit === 'unspecified'">Seniority is unclear in this listing.</p>
            <p v-else-if="match.seniority_fit">
              {{ match.seniority_fit === 'preferred' ? 'Matches your target seniority' : 'Different from your target seniority' }}
              ({{ match.seniority }}, from {{ match.seniority_source === 'title' ? 'the job title' : 'the provider' }}).
            </p>
            <p v-if="match.eligibility_text">Eligible locations: {{ listingText(match.eligibility_text) }}</p>
            <p v-if="match.experience_fit === 'meets_floor'">
              Listed seniority is at or below the supplied experience floor.
            </p>
            <p v-else-if="match.experience_fit === 'below_floor'">
              Supplied experience is below the conservative floor for this recognized seniority.
            </p>
            <p v-else-if="match.experience_fit === 'unspecified'">
              Experience relevance is unclear in this listing.
            </p>
            <p v-if="match.employment_type_fit === 'preferred'">Matches your selected employment type.</p>
            <p v-else-if="match.employment_type_fit === 'unspecified'">Employment type unspecified.</p>
            <p v-else-if="match.employment_type_fit === 'different'">
              Different employment type from your preference ({{ match.employment_type || 'unknown' }}).
            </p>
            <dl v-if="match.description_skill_priorities">
              <template v-for="(skills, priority) in match.description_skill_priorities" :key="priority">
                <template v-if="Object.keys(skills).length">
                  <dt>{{ priority === 'required' ? 'Required skills' : 'Preferred skills' }}</dt>
                  <dd v-for="(heading, skill) in skills" :key="skill">
                    {{ skill }} · Listing section “{{ heading }}”
                  </dd>
                </template>
              </template>
            </dl>
            <p>Selected: {{ match.matched_skills.join(', ') }}</p>
            <p v-if="match.unselected_skills.length">Other mentions: {{ match.unselected_skills.join(', ') }}</p>
          </li>
        </ol>
      </section>
      <section class="career-guidance" aria-labelledby="career-guidance-title">
        <h2 id="career-guidance-title">Compare target career paths</h2>
        <p>
          Compare up to three role groups using current healthy listings with
          description evidence. Counts are distinct canonical jobs; description
          coverage is shown separately. These signals are not hiring odds or a
          qualification assessment. This comparison is market-wide and does not
          apply your location, work setup, or employment preferences.
        </p>
        <details class="career-guidance-help disclosure-reveal">
          <summary>How to use this comparison</summary>
          <ol>
            <li>Choose up to three roles from the picker. Browse the list or type to narrow it; use the X on a selected role to remove it.</li>
            <li>Select the skills you have reviewed in your profile, then choose Compare paths.</li>
          </ol>
          <h3>How to read the results</h3>
          <ul>
            <li><strong>Role sample</strong> shows how many current job postings are in that role group, and how many have usable skill descriptions.</li>
            <li><strong>Your skills</strong> shows how many of your selected profile skills appear in at least one posting for that role. This is overlap across the role's postings, not a count of jobs matching your whole profile.</li>
            <li><strong>Skills to explore</strong> are other skills found in those postings that aren't selected in your profile. Counts show how often each appears; required or preferred counts are included when a posting clearly labels them.</li>
            <li><strong>Examples</strong> link to postings where an individual skill was found. They don't mean one posting contains all your selected skills.</li>
          </ul>
          <p>
            Frequent mentions can help you decide what may be worth exploring for your goals; they aren't a personalized learning plan or a requirement to learn every skill. This comparison summarizes role groups rather than listing jobs matched to your profile. Job matches above are separate and use your selected profile skills and candidate filters, not your target roles.
          </p>
        </details>
        <ChipSelect
          v-model="roleSearch"
          class="role-search-select"
          title="Search target role titles"
          placeholder="e.g. Data Engineer"
          clear-label="Clear target role title search"
          :help="`Select up to three target role titles. ${selectedRoles.length} of 3 selected.`"
          clear-all-label="Clear all target role titles"
          @clear-all="selectedRoles = []"
          :selected="selectedRoles"
          :options="roleOptions"
          :loading="loadingRoles || roleSearchPending"
          :limit="3"
          @open="openRoleSearch"
          @close="closeRoleSearch"
          @select="addRole"
          @remove="removeRole($event.value)"
        >
          <template #status>
            <p v-if="roleSearch.trim().length === 1">Type at least two characters to search target role titles.</p>
            <LoadingRows v-else-if="loadingRoles || roleSearchPending" label="Searching target role titles…" />
            <RetryAlert
              v-else-if="roleSearchFailed"
              severity="error"
              retry-label="Retry target role title search"
              @retry="searchRoles"
            >
              Target role titles could not be searched.
            </RetryAlert>
            <p v-else role="status">No target role titles match this search.</p>
          </template>
          <template #default="{ item }">
            {{ item.label }} · {{ item.covered_jobs }} of {{ item.jobs }} jobs with descriptions
          </template>
        </ChipSelect>
        <p v-if="!selectedSkills.length">Select at least one reviewed skill to compare role evidence.</p>
        <button
          type="button"
          :disabled="!selectedSkills.length || !selectedRoles.length || loadingGuidance"
          @click="comparePaths"
        >
          Compare paths
        </button>
        <LoadingRows v-if="loadingGuidance" label="Comparing role evidence…" />
        <RetryAlert
          v-if="guidanceFailed"
          severity="error"
          retry-label="Retry comparison"
          @retry="comparePaths"
        >
          Career evidence could not be loaded.
        </RetryAlert>
        <template v-if="comparisons">
          <p role="status">
            Required and preferred counts use only explicitly labeled listing
            sections. Unselected skills are ordered by explicit required
            mentions, then listing frequency; decide learning priorities
            based on your own goals and constraints.
          </p>
          <ol class="career-paths">
            <li v-for="path in comparisons" :key="path.value">
              <h3>{{ path.label }}</h3>
              <p>
                {{ path.covered_jobs }} of {{ path.jobs }} current healthy jobs had
                usable skill descriptions. {{ path.selectedSkillCount }} of
                {{ selectedSkills.length }} selected profile skills appear in this role evidence.
                Observed {{ date(path.oldest_observation) }} to
                {{ date(path.latest_observation) }}.
              </p>
              <h4>Skills to explore for this role</h4>
              <p v-if="!path.gaps.length">No additional tracked skills were found in the covered listings.</p>
              <p v-else>
                These skills appear in current postings but aren't selected in your profile.
                Their frequency may help you decide what to explore; it doesn't mean
                you need every skill.
              </p>
              <ul v-if="path.gaps.length">
                <li v-for="skill in path.gaps" :key="skill.label">
                  <strong>{{ skill.label }}</strong>
                  · mentioned in {{ skill.jobs }} of {{ path.covered_jobs }} covered jobs
                  <span v-if="skill.required_jobs">
                    · explicitly required in {{ skill.required_jobs }}
                  </span>
                  <span v-if="skill.preferred_jobs">
                    · explicitly preferred in {{ skill.preferred_jobs }}
                  </span>
                  <details>
                    <summary>View attributed listing examples</summary>
                    <ul>
                      <li v-for="example in skill.examples" :key="example.source_url">
                        <a
                          v-if="safeLink(example.source_url)"
                          :href="safeLink(example.source_url)"
                          target="_blank"
                          rel="noopener noreferrer"
                        >
                          {{ example.title }} · {{ example.attribution }}
                        </a>
                      </li>
                    </ul>
                  </details>
                </li>
              </ul>
            </li>
          </ol>
        </template>
      </section>
    </template>
  </section>
</template>

<style scoped>
.profile fieldset { margin-block: 1rem; min-inline-size: 0; }
.account-controls {
  margin-block-end: 1.25rem;
  padding-block-end: .75rem;
  border-block-end: 1px solid var(--control-border);
}
.save-confirmation, .account-header {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: .5rem;
}
.account-header strong { margin-inline-end: auto; }
.account-header :deep(.icon-button) { border: 0; background: transparent; }
.account-header :deep(.icon-button:enabled:hover) { box-shadow: none; }

.skill-search-control { margin-block: .75rem; }
.button-link {
  display: inline-block;
  margin-block: .25rem;
  padding: .45rem .75rem;
  border: 1px solid var(--control-border);
  border-radius: .3rem;
  color: inherit;
  text-decoration: none;
}
.evidence { padding: 0; list-style: none; }
.evidence > li { margin-block: .75rem; }
.career-guidance-help { margin-block: .75rem; }
.career-guidance-help ol { margin-block: .5rem; }
.role-search-select { max-width: 32rem; }

.career-guidance > button { margin-block: 1rem; }
.career-paths > li { margin-block: 1rem; }
.career-paths details { margin-block-start: .35rem; }
.profile-fields {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 16rem), 1fr));
  gap: 1rem;
}
.profile-fields label { display: grid; align-content: start; gap: .25rem; }
.profile-fields textarea { resize: vertical; }
</style>
