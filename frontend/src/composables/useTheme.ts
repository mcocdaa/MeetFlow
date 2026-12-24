import { computed, ref } from 'vue'

export type ThemePreference = 'system' | 'light' | 'dark'
export type ResolvedTheme = 'light' | 'dark'

const STORAGE_KEY = 'meetflow_theme'

function readStoredPreference(): ThemePreference {
  try {
    const raw = window.localStorage?.getItem(STORAGE_KEY)
    if (raw === 'light' || raw === 'dark' || raw === 'system') return raw
  } catch {
    // ignore storage failures in restricted contexts
  }
  return 'system'
}

function readSystemDark(): boolean {
  try {
    return window.matchMedia?.('(prefers-color-scheme: dark)').matches ?? false
  } catch {
    return false
  }
}

export const themePreference = ref<ThemePreference>(readStoredPreference())
const systemPrefersDark = ref<boolean>(readSystemDark())

export const resolvedTheme = computed<ResolvedTheme>(() => {
  if (themePreference.value === 'system') {
    return systemPrefersDark.value ? 'dark' : 'light'
  }
  return themePreference.value
})

export const isDarkTheme = computed<boolean>(() => resolvedTheme.value === 'dark')

export function applyThemeToDocument(): void {
  if (typeof document === 'undefined') return
  const resolved = resolvedTheme.value
  document.documentElement.dataset.theme = resolved
  document.documentElement.style.colorScheme = resolved
}

export function setThemePreference(next: ThemePreference): void {
  themePreference.value = next
  try {
    window.localStorage?.setItem(STORAGE_KEY, next)
  } catch {
    // ignore storage failures
  }
  applyThemeToDocument()
}

let initialized = false

export function initTheme(): void {
  applyThemeToDocument()
  if (initialized || typeof window === 'undefined') return
  initialized = true

  try {
    const media = window.matchMedia?.('(prefers-color-scheme: dark)')
    if (media && typeof media.addEventListener === 'function') {
      media.addEventListener('change', (event) => {
        systemPrefersDark.value = event.matches
        applyThemeToDocument()
      })
    }
  } catch {
    // ignore matchMedia absence
  }

  window.addEventListener('storage', (event) => {
    if (event.key === STORAGE_KEY) {
      themePreference.value = readStoredPreference()
      applyThemeToDocument()
    }
  })
}

export function resetThemeForTest(): void {
  themePreference.value = 'system'
  systemPrefersDark.value = false
  try {
    window.localStorage?.removeItem(STORAGE_KEY)
  } catch {
    // ignore
  }
  applyThemeToDocument()
}
