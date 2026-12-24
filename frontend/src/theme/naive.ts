/**
 * Naive UI theme overrides (neutral warm-white light & neutral charcoal dark)
 * and status tone mapping.
 *
 * Status colors have a single source of truth here (`statusTone`/`priorityTone`).
 */

import type { GlobalThemeOverrides } from 'naive-ui'

export type StatusTone = 'success' | 'warning' | 'completed' | 'error' | 'muted'

const SHARED_FONT =
  'Inter, ui-sans-serif, system-ui, -apple-system, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif'

const SHARED_COMPONENTS: Pick<GlobalThemeOverrides, 'Button' | 'Tag' | 'Card' | 'Input'> = {
  Button: {
    heightMedium: '40px',
    heightSmall: '34px',
    borderRadiusMedium: '9px',
    fontWeight: '700',
  },
  Tag: {
    borderRadius: '999px',
  },
  Card: {
    borderRadius: '14px',
  },
  Input: {
    borderRadius: '9px',
  },
}

export const naiveThemeOverrides: GlobalThemeOverrides = {
  common: {
    primaryColor: '#0b6a58',
    primaryColorHover: '#0d7c67',
    primaryColorPressed: '#075044',
    primaryColorSuppl: '#0d7c67',
    successColor: '#2f9e68',
    warningColor: '#e9a23b',
    errorColor: '#ae3f36',
    infoColor: '#0b6a58',
    borderRadius: '9px',
    textColorBase: '#16191f',
    textColor1: '#16191f',
    textColor2: '#48505c',
    textColor3: '#656e7c',
    borderColor: '#e2e5ea',
    dividerColor: '#eaedf1',
    bodyColor: '#fafafa',
    cardColor: '#ffffff',
    modalColor: '#ffffff',
    popoverColor: '#ffffff',
    tableColor: '#ffffff',
    fontFamily: SHARED_FONT,
  },
  ...SHARED_COMPONENTS,
  DataTable: {
    thColor: '#f6f7f9',
    tdColor: '#ffffff',
    borderColor: '#eaedf1',
  },
}

export const naiveDarkThemeOverrides: GlobalThemeOverrides = {
  common: {
    primaryColor: '#2aa88e',
    primaryColorHover: '#38ba9f',
    primaryColorPressed: '#1f8a74',
    primaryColorSuppl: '#38ba9f',
    successColor: '#3cb371',
    warningColor: '#eab354',
    errorColor: '#e06666',
    infoColor: '#2aa88e',
    borderRadius: '9px',
    textColorBase: '#edf0f5',
    textColor1: '#edf0f5',
    textColor2: '#c4cbd6',
    textColor3: '#959fae',
    borderColor: '#2a303c',
    dividerColor: '#242934',
    bodyColor: '#0f1115',
    cardColor: '#171a21',
    modalColor: '#171a21',
    popoverColor: '#1d212a',
    tableColor: '#171a21',
    inputColor: '#12151b',
    fontFamily: SHARED_FONT,
  },
  ...SHARED_COMPONENTS,
  DataTable: {
    thColor: '#1c2029',
    tdColor: '#171a21',
    borderColor: '#262b36',
  },
}

const SUCCESS_STATUSES = new Set([
  'active',
  'in_progress',
  'final',
  'done',
  'resolved',
  'applied',
  'approved',
  'on_track',
  'succeeded',
])

const WARNING_STATUSES = new Set([
  'pending',
  'draft',
  'ready',
  'planned',
  'open',
  'proposed',
  'scheduled',
  'queued',
  'requesting',
  'at_risk',
  'changes_requested',
])

const COMPLETED_STATUSES = new Set(['completed', 'skipped', 'interrupted'])

const ERROR_STATUSES = new Set([
  'rejected',
  'canceled',
  'withdrawn',
  'superseded',
  'dropped',
  'failed',
  'off_track',
])

const MUTED_STATUSES = new Set(['disabled', 'archived', 'dismissed'])

const PRIORITY_TONES: Record<string, StatusTone> = {
  urgent: 'error',
  high: 'warning',
  normal: 'muted',
  low: 'completed',
}

/** Maps any entity status to a presentation tone; unknown statuses fall back to neutral. */
export function statusTone(status: string): StatusTone {
  if (SUCCESS_STATUSES.has(status)) return 'success'
  if (WARNING_STATUSES.has(status)) return 'warning'
  if (COMPLETED_STATUSES.has(status)) return 'completed'
  if (ERROR_STATUSES.has(status)) return 'error'
  if (MUTED_STATUSES.has(status)) return 'muted'
  return 'muted'
}

/** Maps an action priority to a presentation tone; unknown priorities fall back to neutral. */
export function priorityTone(priority: string): StatusTone {
  return PRIORITY_TONES[priority] ?? 'muted'
}
