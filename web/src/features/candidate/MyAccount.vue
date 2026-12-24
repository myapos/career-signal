<script setup lang="ts">
import { LogOut, Trash2 } from '@lucide/vue'
import { onMounted } from 'vue'
import { useAccountSession } from '@/features/candidate/utils/useCandidateAccount'
import IconButton from '@/shared/IconButton.vue'
import LoadingRows from '@/shared/LoadingRows.vue'
import RetryAlert from '@/shared/RetryAlert.vue'

const {
  session, loading, loadFailed, load, signingOut, signOutFailed,
  canWrite, logout, deleteProfile, completed,
} = useAccountSession()

onMounted(load)

function confirmDeletion() {
  if (window.confirm('Permanently delete your CareerSignal profile and sign out? Your Google account will be unaffected.')) {
    void deleteProfile()
  }
}
</script>

<template>
  <section class="panel account" aria-label="Account settings">
    <h2 class="section-title">My Account</h2>
    <LoadingRows v-if="loading" label="Checking sign-in…" />
    <RetryAlert v-else-if="loadFailed" severity="error" retry-label="Retry sign-in status" @retry="load">
      We couldn’t check whether you’re signed in.
    </RetryAlert>
    <template v-else-if="session">
      <div class="session-row">
        <strong>{{ session.authenticated ? 'Signed in with Google' : 'Signed out' }}</strong>
        <IconButton
          v-if="session.authenticated"
          :icon="LogOut"
          label="Sign out"
          plain
          align="end"
          :disabled="!canWrite || signingOut"
          @click="logout"
        />
        <a v-else-if="session.enabled" class="button-link" href="/api/v1/auth/google">Sign in with Google</a>
      </div>
      <p v-if="session.authenticated && session.email">{{ session.email }}</p>
      <p v-if="completed === 'deleted'" role="status">Your profile was deleted and you’re signed out.</p>
      <p v-if="signOutFailed" role="alert">We couldn’t complete that action. Please try again.</p>
      <p v-if="!session.enabled">Google sign-in is unavailable. You can try the sample CV on the Candidate page.</p>
      <p v-else-if="session.authenticated">Signing out keeps your saved profile for your next visit.</p>
      <p v-else>Sign in to save your profile. Google will bring you back to the Candidate page.</p>
      <section>
        <h2>Candidate profile</h2>
        <p>CareerSignal saves your skills and details in its database on this computer. Google verifies your identity and receives no profile edits.</p>
        <a href="/candidate">{{ session.authenticated ? 'Edit candidate profile' : 'Try the sample CV' }}</a>
      </section>
      <section v-if="session.authenticated" class="session-row">
        <div>
          <h2>Delete profile</h2>
          <p>This permanently removes your saved details and signs you out. Your Google account stays intact.</p>
        </div>
        <IconButton
          :icon="Trash2"
          label="Delete profile"
          class="delete-action"
          plain
          align="end"
          :disabled="!canWrite || signingOut"
          @click="confirmDeletion"
        />
      </section>
    </template>
  </section>
</template>

<style scoped>
.account .section-title { margin-block-end: 1rem; }
.account { overflow-wrap: anywhere; }
.account h2 { font-size: 1.15rem; margin: 0; }
.account p { margin-block: .5rem; }
.account section {
  margin-block-start: 1.25rem;
  padding-block-start: 1.25rem;
  border-block-start: 1px solid var(--control-border);
}
.session-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: .75rem;
  flex-wrap: wrap;
}
.session-row > div { flex: 1 1 12rem; }
</style>
