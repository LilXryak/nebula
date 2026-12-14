<template>
  <div class="nebula-bg relative min-h-screen flex items-center justify-center p-4 overflow-hidden bg-slate-50 dark:bg-[#070913] text-slate-900 dark:text-white">
    <!-- Ambient cosmic orbs -->
    <div class="pointer-events-none absolute -top-32 -left-24 w-96 h-96 rounded-full bg-violet-600/20 blur-3xl"></div>
    <div class="pointer-events-none absolute -bottom-32 -right-24 w-96 h-96 rounded-full bg-cyan-500/20 blur-3xl"></div>

    <div class="glass-card relative z-10 w-full max-w-md p-8 sm:p-10 rounded-3xl text-center bg-white/80 dark:bg-slate-900/70 backdrop-blur-2xl border border-slate-200/80 dark:border-white/10 shadow-2xl">
      <!-- Cosmic 404 Emblem -->
      <div class="relative mx-auto w-24 h-24 mb-6 flex items-center justify-center">
        <div class="absolute inset-0 rounded-full bg-gradient-to-tr from-violet-600/30 to-cyan-400/30 blur-xl animate-pulse"></div>
        <div class="relative w-20 h-20 rounded-2xl bg-gradient-to-br from-violet-600 to-cyan-500 flex items-center justify-center shadow-lg shadow-violet-600/30">
          <svg class="w-10 h-10 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path
              stroke-linecap="round"
              stroke-linejoin="round"
              stroke-width="1.7"
              d="M9.172 16.172a4 4 0 015.656 0M9 10h.01M15 10h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
            />
          </svg>
        </div>
      </div>

      <p class="text-xs font-bold uppercase tracking-[0.25em] text-violet-600 dark:text-violet-400 mb-2">
        Ошибка 404
      </p>
      <h1 class="text-3xl font-bold tracking-tight text-slate-900 dark:text-white mb-3">
        Страница не найдена
      </h1>
      <p class="text-sm text-slate-600 dark:text-slate-300 leading-relaxed mb-8">
        Похоже, эта комната уже завершена, ссылка устарела или в адресе закралась опечатка.
      </p>

      <div class="flex flex-col sm:flex-row gap-3">
        <button
          type="button"
          @click="goBack"
          class="btn-secondary flex-1 inline-flex items-center justify-center gap-2 py-3 px-4 rounded-xl text-sm font-medium bg-slate-200/80 hover:bg-slate-200 dark:bg-white/10 dark:hover:bg-white/15 text-slate-800 dark:text-white transition"
        >
          <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10 19l-7-7m0 0l7-7m-7 7h18" />
          </svg>
          Назад
        </button>
        <button
          type="button"
          @click="goHome"
          class="btn-primary flex-1 inline-flex items-center justify-center gap-2 py-3 px-4 rounded-xl text-sm font-semibold text-white bg-gradient-to-r from-violet-600 to-indigo-600 hover:from-violet-500 hover:to-indigo-500 shadow-lg shadow-violet-600/25 transition"
        >
          <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0a1 1 0 001-1v-4a1 1 0 011-1h2a1 1 0 011 1v4a1 1 0 001 1m-6 0h6" />
          </svg>
          На главную
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { useRouter } from 'vue-router'

const router = useRouter()

const goHome = () => {
  router.push('/')
}

const goBack = () => {
  if (window.history.length > 1) {
    router.go(-1)
  } else {
    router.push('/')
  }
}
</script>
