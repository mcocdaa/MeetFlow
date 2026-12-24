<script setup lang="ts">
import { Bell, Check, Monitor, Moon, Sun } from '@lucide/vue'
import {
  NConfigProvider, NDialogProvider, NDropdown, NIcon, NLayout, NLayoutContent,
  NMessageProvider, darkTheme, dateZhCN, zhCN, type DropdownOption,
} from 'naive-ui'
import { computed, h, onBeforeUnmount, onMounted, watch } from 'vue'
import { RouterView, useRouter } from 'vue-router'

import { api } from './api/client'
import { clearSession, session, type SessionUser } from './auth/session'
import AppAvatar from './components/AppAvatar.vue'
import AppSidebar from './components/AppSidebar.vue'
import { resetUnread, startUnreadPolling } from './composables/useInboxUnread'
import {
  initTheme, isDarkTheme, setThemePreference, themePreference, type ThemePreference,
} from './composables/useTheme'
import { resetUserNames } from './composables/useUserNameMap'
import { vTooltip } from './directives/tooltip'
import { useI18n } from './i18n'
import { loadPluginFrontendModules } from './plugins/runtime'
import { naiveDarkThemeOverrides, naiveThemeOverrides } from './theme/naive'

const router = useRouter()
const { locale, toggleLocale, tr } = useI18n()

function renderThemeIcon(mode: ThemePreference) {
  const Icon = mode === 'light' ? Sun : mode === 'dark' ? Moon : Monitor
  return () => h(NIcon, { size: 15 }, { default: () => h(Icon, { size: 15, 'aria-hidden': 'true' }) })
}

function renderThemeLabel(label: string, mode: ThemePreference) {
  return () =>
    h('span', { class: 'account-theme-option' }, [
      label,
      themePreference.value === mode
        ? h(Check, { size: 14, class: 'account-theme-check', 'aria-hidden': 'true' })
        : null,
    ])
}

const accountOptions = computed<DropdownOption[]>(() => [
  { key: 'account', label: tr('账号设置', 'Account Settings') },
  { type: 'divider', key: 'd-theme' },
  {
    type: 'group',
    key: 'theme-group',
    label: tr('外观主题', 'Appearance'),
    children: [
      {
        key: 'theme:system',
        label: renderThemeLabel(tr('跟随系统', 'System'), 'system'),
        icon: renderThemeIcon('system'),
      },
      {
        key: 'theme:light',
        label: renderThemeLabel(tr('浅色', 'Light'), 'light'),
        icon: renderThemeIcon('light'),
      },
      {
        key: 'theme:dark',
        label: renderThemeLabel(tr('深色', 'Dark'), 'dark'),
        icon: renderThemeIcon('dark'),
      },
    ],
  },
  { type: 'divider', key: 'd-logout' },
  { key: 'logout', label: tr('退出登录', 'Sign Out') },
])

function onLoggedIn(user: SessionUser) {
  session.user = user
  session.loaded = true
  void loadPluginFrontendModules()
  router.push('/')
}

async function logout() {
  try { await api('/api/auth/logout', { method: 'POST' }) }
  finally {
    clearSession()
    await router.push('/login')
  }
}

async function onAccountSelect(key: string | number) {
  if (key === 'logout') {
    await logout()
    return
  }
  if (key === 'account') {
    await router.push('/account')
    return
  }
  if (key === 'theme:system' || key === 'theme:light' || key === 'theme:dark') {
    setThemePreference(key.slice('theme:'.length) as ThemePreference)
  }
}

function handleAuthExpired() {
  clearSession()
  router.push('/login')
}

// The shell owns the only unread poller: it starts with a session and stops (plus resets the
// cue) on logout or session expiry. Views refresh through `refreshUnread()` instead.
let stopUnreadPolling: (() => void) | null = null

watch(
  () => session.user,
  (user) => {
    stopUnreadPolling?.()
    stopUnreadPolling = null
    if (user) stopUnreadPolling = startUnreadPolling(router)
    else {
      resetUnread()
      resetUserNames()
    }
  },
  { immediate: true },
)

onMounted(() => {
  initTheme()
  window.addEventListener('meetflow:auth-expired', handleAuthExpired)
})
onBeforeUnmount(() => {
  window.removeEventListener('meetflow:auth-expired', handleAuthExpired)
  stopUnreadPolling?.()
  stopUnreadPolling = null
})
</script>

<template>
  <NConfigProvider
    :theme="isDarkTheme ? darkTheme : null"
    :theme-overrides="isDarkTheme ? naiveDarkThemeOverrides : naiveThemeOverrides"
    :locale="locale === 'zh' ? zhCN : null"
    :date-locale="locale === 'zh' ? dateZhCN : null"
  >
    <NMessageProvider>
      <NDialogProvider>
        <div class="app-shell">
          <template v-if="session.user">
            <NLayout has-sider class="shell-layout">
              <AppSidebar />
              <NLayoutContent class="workspace-main">
                <header class="workspace-topbar">
                  <div class="topbar-actions topbar-right">
                    <button
                      type="button"
                      class="lang-toggle-btn"
                      data-action="toggle-locale"
                      data-testid="lang-toggle-btn"
                      v-tooltip="locale === 'zh' ? 'Switch to English' : '切换到中文'"
                      :aria-label="locale === 'zh' ? 'Switch to English' : '切换到中文'"
                      @click="toggleLocale"
                    >
                      <svg class="icon" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10"/><path d="M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20"/><path d="M2 12h20"/></svg>
                      <span class="lang-label">{{ locale === 'zh' ? 'EN' : '中文' }}</span>
                    </button>
                    <button
                      type="button"
                      class="icon-button"
                      v-tooltip="tr('收件箱', 'Inbox')"
                      :aria-label="tr('收件箱', 'Inbox')"
                      @click="router.push('/inbox')"
                    >
                      <NIcon :size="18"><Bell :size="18" aria-hidden="true" /></NIcon>
                    </button>
                    <NDropdown :options="accountOptions" trigger="click" @select="onAccountSelect">
                      <button type="button" class="account-menu-trigger" :aria-label="tr('账户菜单', 'Account menu')">
                        <AppAvatar :name="session.user.display_name" :color="session.user.avatar_color" :size="30" />
                        <span>{{ session.user.display_name }}</span>
                      </button>
                    </NDropdown>
                  </div>
                </header>
                <RouterView @logged-in="onLoggedIn" />
              </NLayoutContent>
            </NLayout>
          </template>
          <RouterView v-else @logged-in="onLoggedIn" />
        </div>
      </NDialogProvider>
    </NMessageProvider>
  </NConfigProvider>
</template>
