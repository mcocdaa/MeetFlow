<script setup lang="ts">
withDefaults(defineProps<{ size?: number }>(), { size: 20 })
</script>

<template>
  <svg
    class="brand-mark-svg"
    :width="size"
    :height="size"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    stroke-width="2.1"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
  >
    <path d="M4 17V7l5.5 6.5L15 7v10" />
    <path d="M18.5 7v10" />
    <circle cx="18.5" cy="17" r="1.4" fill="currentColor" stroke="none" />
  </svg>
</template>
