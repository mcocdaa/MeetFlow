import type { Directive } from 'vue'

const SUPPORTS_POPOVER =
  typeof HTMLElement !== 'undefined' &&
  Object.prototype.hasOwnProperty.call(HTMLElement.prototype, 'popover')

let tooltipEl: HTMLDivElement | null = null
let activeTrigger: HTMLElement | null = null
let globalListenersAttached = false

interface TooltipBindingState {
  text: string
  onEnter: () => void
  onLeave: () => void
}

const stateMap = new WeakMap<HTMLElement, TooltipBindingState>()

function isPopoverOpen(el: HTMLDivElement): boolean {
  if (!SUPPORTS_POPOVER) return el.classList.contains('is-open')
  try {
    return el.matches(':popover-open')
  } catch {
    return false
  }
}

function openPopover(el: HTMLDivElement): void {
  if (!SUPPORTS_POPOVER) {
    el.classList.add('is-open')
    return
  }
  try {
    if (el.matches(':popover-open')) el.hidePopover()
    el.showPopover()
  } catch {
    el.classList.add('is-open')
  }
}

function closePopover(el: HTMLDivElement): void {
  if (!SUPPORTS_POPOVER) {
    el.classList.remove('is-open')
    return
  }
  try {
    if (el.matches(':popover-open')) el.hidePopover()
  } catch {
    // ignore
  }
  el.classList.remove('is-open')
}

function hideTooltip(): void {
  if (activeTrigger) {
    activeTrigger.removeAttribute('aria-describedby')
    activeTrigger = null
  }
  if (tooltipEl) closePopover(tooltipEl)
}

function ensureGlobalListeners(): void {
  if (globalListenersAttached || typeof window === 'undefined') return
  globalListenersAttached = true

  document.addEventListener(
    'keydown',
    (event) => {
      if (event.key === 'Escape' && tooltipEl && isPopoverOpen(tooltipEl)) {
        event.preventDefault()
        event.stopImmediatePropagation()
        hideTooltip()
      }
    },
    true,
  )
  window.addEventListener('scroll', hideTooltip, true)
  window.addEventListener('resize', () => {
    if (activeTrigger) positionTooltip(activeTrigger)
  })
}

function ensureTooltipEl(): HTMLDivElement | null {
  if (typeof document === 'undefined' || !document.body) return null
  if (tooltipEl && document.body.contains(tooltipEl)) return tooltipEl
  tooltipEl = document.createElement('div')
  tooltipEl.id = 'mf-tooltip'
  tooltipEl.className = 'mf-tooltip' + (SUPPORTS_POPOVER ? '' : ' mf-tooltip-fallback')
  tooltipEl.setAttribute('role', 'tooltip')
  if (SUPPORTS_POPOVER) {
    tooltipEl.setAttribute('popover', 'manual')
  }
  document.body.appendChild(tooltipEl)
  ensureGlobalListeners()
  return tooltipEl
}

function positionTooltip(trigger: HTMLElement): void {
  const tip = ensureTooltipEl()
  const state = stateMap.get(trigger)
  const text = state?.text.trim() ?? ''
  if (!tip || !text || !document.contains(trigger)) {
    hideTooltip()
    return
  }

  tip.textContent = text
  tip.style.left = '-9999px'
  tip.style.top = '-9999px'
  openPopover(tip)

  const rect = trigger.getBoundingClientRect()
  const tipRect = tip.getBoundingClientRect()
  if (rect.width === 0 && rect.height === 0) return

  const gap = 8
  const pad = 8
  const vw = window.innerWidth
  const vh = window.innerHeight
  const preferBottom = Boolean(trigger.closest('.workspace-topbar, .focus-topbar'))

  let top = preferBottom ? rect.bottom + gap : rect.top - tipRect.height - gap
  let placement: 'top' | 'bottom' = preferBottom ? 'bottom' : 'top'

  if (preferBottom && top + tipRect.height > vh - pad && rect.top - tipRect.height - gap >= pad) {
    top = rect.top - tipRect.height - gap
    placement = 'top'
  } else if (!preferBottom && top < pad) {
    const below = rect.bottom + gap
    if (below + tipRect.height <= vh - pad || vh - rect.bottom >= rect.top) {
      top = below
      placement = 'bottom'
    }
  }
  top = Math.max(pad, Math.min(top, Math.max(pad, vh - tipRect.height - pad)))

  const centerX = rect.left + rect.width / 2
  const left = Math.max(pad, Math.min(centerX - tipRect.width / 2, Math.max(pad, vw - tipRect.width - pad)))

  tip.dataset.placement = placement
  tip.style.left = `${Math.round(left)}px`
  tip.style.top = `${Math.round(top)}px`
}

function showTooltip(trigger: HTMLElement): void {
  const state = stateMap.get(trigger)
  if (!state || !state.text.trim()) {
    hideTooltip()
    return
  }
  if (activeTrigger && activeTrigger !== trigger) {
    activeTrigger.removeAttribute('aria-describedby')
  }
  activeTrigger = trigger
  trigger.setAttribute('aria-describedby', 'mf-tooltip')
  positionTooltip(trigger)
}

export const vTooltip: Directive<HTMLElement, string | undefined | null> = {
  mounted(el, binding) {
    const state: TooltipBindingState = {
      text: typeof binding.value === 'string' ? binding.value : '',
      onEnter: () => showTooltip(el),
      onLeave: () => {
        if (activeTrigger === el) hideTooltip()
      },
    }
    stateMap.set(el, state)
    el.addEventListener('mouseenter', state.onEnter)
    el.addEventListener('focusin', state.onEnter)
    el.addEventListener('mouseleave', state.onLeave)
    el.addEventListener('focusout', state.onLeave)
  },
  updated(el, binding) {
    const state = stateMap.get(el)
    if (!state) return
    state.text = typeof binding.value === 'string' ? binding.value : ''
    if (activeTrigger === el) {
      if (state.text.trim()) positionTooltip(el)
      else hideTooltip()
    }
  },
  unmounted(el) {
    const state = stateMap.get(el)
    if (state) {
      el.removeEventListener('mouseenter', state.onEnter)
      el.removeEventListener('focusin', state.onEnter)
      el.removeEventListener('mouseleave', state.onLeave)
      el.removeEventListener('focusout', state.onLeave)
      stateMap.delete(el)
    }
    if (activeTrigger === el) hideTooltip()
  },
}
