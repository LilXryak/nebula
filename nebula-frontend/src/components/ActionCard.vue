<template>
  <button
    type="button"
    :disabled="loading"
    @click="$emit('click')"
    class="group relative w-full text-left overflow-hidden rounded-2xl p-6 transition-all duration-300 border backdrop-blur-xl focus:outline-none focus:ring-2 focus:ring-violet-500/60 disabled:opacity-70 disabled:cursor-wait hover:-translate-y-1"
    :class="cardClasses"
  >
    <!-- Ambient radial glow -->
    <div
      class="pointer-events-none absolute -top-16 -right-16 h-44 w-44 rounded-full blur-3xl transition-opacity duration-500 opacity-30 group-hover:opacity-60"
      :class="glowClasses"
    ></div>

    <div class="relative z-10 flex items-start justify-between gap-4 mb-5">
      <div
        class="w-14 h-14 rounded-2xl flex items-center justify-center shadow-lg transition-transform duration-300 group-hover:scale-105"
        :class="iconBoxClasses"
      >
        <div
          v-if="loading"
          class="w-6 h-6 rounded-full border-2 border-white/30 border-t-white animate-spin"
        ></div>

        <!-- Video icon -->
        <svg
          v-else-if="icon === 'video'"
          class="w-7 h-7 text-white"
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
        >
          <path
            stroke-linecap="round"
            stroke-linejoin="round"
            stroke-width="1.8"
            d="M15 10l4.553-2.276A1 1 0 0121 8.618v6.764a1 1 0 01-1.447.894L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z"
          />
        </svg>

        <!-- Chat icon -->
        <svg
          v-else-if="icon === 'chat'"
          class="w-7 h-7 text-white"
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
        >
          <path
            stroke-linecap="round"
            stroke-linejoin="round"
            stroke-width="1.8"
            d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z"
          />
        </svg>

        <!-- Login / Join icon -->
        <svg
          v-else-if="icon === 'login'"
          class="w-7 h-7 text-white"
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
        >
          <path
            stroke-linecap="round"
            stroke-linejoin="round"
            stroke-width="1.8"
            d="M11 16l-4-4m0 0l4-4m-4 4h14m-5 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h7a3 3 0 013 3v1"
          />
        </svg>

        <!-- Default Plus icon -->
        <svg
          v-else
          class="w-7 h-7 text-white"
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
        >
          <path
            stroke-linecap="round"
            stroke-linejoin="round"
            stroke-width="2"
            d="M12 6v6m0 0v6m0-6h6m-6 0H6"
          />
        </svg>
      </div>

      <span
        v-if="badge"
        class="inline-flex items-center px-2.5 py-1 rounded-full text-xs font-medium border"
        :class="badgeClasses"
      >
        {{ badge }}
      </span>
    </div>

    <div class="relative z-10">
      <h3 class="text-xl font-semibold text-slate-900 dark:text-white tracking-tight mb-1.5">
        {{ title }}
      </h3>
      <p class="text-sm text-slate-600 dark:text-slate-300/90 leading-relaxed">
        {{ description }}
      </p>
    </div>

    <div class="relative z-10 mt-5 flex items-center justify-between pt-4 border-t border-slate-200/70 dark:border-white/10">
      <span class="text-xs font-semibold uppercase tracking-wider" :class="ctaTextClasses">
        {{ ctaLabel }}
      </span>
      <span
        class="w-8 h-8 rounded-full flex items-center justify-center bg-slate-900/5 dark:bg-white/10 text-slate-700 dark:text-white transition-transform duration-300 group-hover:translate-x-1"
      >
        <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
        </svg>
      </span>
    </div>
  </button>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  title: {
    type: String,
    required: true,
  },
  description: {
    type: String,
    required: true,
  },
  icon: {
    type: String,
    default: 'plus',
  },
  accent: {
    type: String,
    default: 'violet', // 'violet' | 'cyan'
  },
  badge: {
    type: String,
    default: '',
  },
  ctaLabel: {
    type: String,
    default: 'Создать комнату',
  },
  loading: {
    type: Boolean,
    default: false,
  },
})

defineEmits(['click'])

const isCyan = computed(() => props.accent === 'cyan')

const cardClasses = computed(() =>
  isCyan.value
    ? 'bg-white/80 dark:bg-slate-900/65 border-slate-200/80 dark:border-cyan-500/20 hover:border-cyan-400/60 dark:hover:border-cyan-400/50 shadow-lg shadow-slate-900/5 dark:shadow-cyan-950/30'
    : 'bg-white/80 dark:bg-slate-900/65 border-slate-200/80 dark:border-violet-500/20 hover:border-violet-400/60 dark:hover:border-violet-400/50 shadow-lg shadow-slate-900/5 dark:shadow-violet-950/30'
)

const glowClasses = computed(() =>
  isCyan.value
    ? 'bg-gradient-to-br from-cyan-400 to-blue-600'
    : 'bg-gradient-to-br from-violet-500 to-fuchsia-600'
)

const iconBoxClasses = computed(() =>
  isCyan.value
    ? 'bg-gradient-to-br from-cyan-500 to-blue-600 shadow-cyan-500/30'
    : 'bg-gradient-to-br from-violet-600 to-indigo-600 shadow-violet-500/30'
)

const badgeClasses = computed(() =>
  isCyan.value
    ? 'bg-cyan-500/10 text-cyan-700 dark:text-cyan-300 border-cyan-500/25'
    : 'bg-violet-500/10 text-violet-700 dark:text-violet-300 border-violet-500/25'
)

const ctaTextClasses = computed(() =>
  isCyan.value
    ? 'text-cyan-600 dark:text-cyan-400'
    : 'text-violet-600 dark:text-violet-400'
)
</script>
