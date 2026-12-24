<script setup lang="ts">
import { watch } from 'vue'
import { LogOut, Menu, Palette, UserRound } from '@lucide/vue'
import { useAccountSession } from '@/features/candidate/utils/useCandidateAccount'

defineProps<{ current: boolean }>()
const emit = defineEmits<{ signedOut: [] }>()
const {
  session, load, loadFailed, loading, canWrite, signingOut, signOutFailed, logout, completed,
} = useAccountSession()

watch(completed, (result) => {
  if (result === 'signed-out') emit('signedOut')
})
</script>

<template>
  <div class="settings">
    <button
      type="button"
      aria-label="Settings"
      title="Settings"
      popovertarget="account-settings"
      :class="{ current }"
    >
      <Menu :size="22" aria-hidden="true" />
    </button>
    <div
      id="account-settings"
      popover="auto"
      @beforetoggle="($event as ToggleEvent).newState === 'open' && load()"
    >
      <strong>Settings</strong>
      <p v-if="loadFailed">Sign-in status unavailable</p>
      <p v-else-if="session?.authenticated">Signed in with Google<br>{{ session.email }}</p>
      <p v-else-if="session">Signed out</p>
      <p v-else>Checking sign-in…</p>
      <a href="/account" :aria-current="current ? 'page' : undefined">
        <UserRound :size="18" aria-hidden="true" /> My Account
      </a>
      <a href="/account#appearance"><Palette :size="18" aria-hidden="true" /> Appearance</a>
      <button
        v-if="session?.authenticated"
        type="button"
        :disabled="loading || signingOut || !canWrite"
        @click="logout"
      >
        <LogOut :size="18" aria-hidden="true" /> {{ signingOut ? 'Signing out…' : 'Sign out' }}
      </button>
      <p v-if="signOutFailed && session?.authenticated" role="alert">Sign-out failed. Please try again.</p>
    </div>
  </div>
</template>

<style scoped>
.settings { margin-inline-start: auto; }
.settings > button {
  display: grid;
  place-items: center;
  inline-size: 44px;
  block-size: 44px;
  color: inherit;
  background: transparent;
  border: 0;
  anchor-name: --settings;
}
.settings > button:is(:hover, .current, :has(+ :popover-open)) {
  background: var(--header-muted);
  color: var(--header);
}
[popover] {
  position: fixed;
  max-block-size: calc(100dvh - 6rem);
  overflow-y: auto;
  inset: 5rem 1rem auto auto;
  position-anchor: --settings;
  top: anchor(bottom, 5rem);
  right: anchor(right, 1rem);
  margin: .4rem 0 0;
  width: min(18rem, calc(100vw - 2rem));
  padding: 1rem;
  color: var(--text);
  background: var(--surface);
  border: 1px solid var(--control-border);
  border-radius: .65rem;
  box-shadow: 0 .6rem 2rem #0003;
  overflow-wrap: anywhere;
}
p { margin: .5rem 0 1rem; font-size: .9rem; }
[popover] button {
  width: 100%;
  color: var(--accent);
  background: transparent;
  border: 0;
  border-radius: 0;
  padding-inline: 0;
}
[popover] button:enabled:hover { color: var(--text); }
a, [popover] button {
  padding-block: .7rem;
  display: flex;
  gap: .5rem;
  align-items: center;
  padding-top: .8rem;
  border-top: 1px solid var(--control-border);
}
</style>
