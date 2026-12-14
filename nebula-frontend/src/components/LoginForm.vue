<template>
  <div class="nebula-bg relative min-h-screen flex items-center justify-center p-4 sm:p-6 overflow-hidden bg-slate-50 dark:bg-[#070913] text-slate-900 dark:text-white transition-colors duration-300">
    <!-- Aurora background glow -->
    <div class="pointer-events-none absolute -top-40 -left-32 w-[30rem] h-[30rem] rounded-full bg-violet-600/25 dark:bg-violet-600/25 blur-[120px]"></div>
    <div class="pointer-events-none absolute -bottom-40 -right-32 w-[28rem] h-[28rem] rounded-full bg-cyan-500/20 dark:bg-cyan-500/20 blur-[120px]"></div>
    <div class="pointer-events-none absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[36rem] h-[20rem] rounded-full bg-indigo-500/10 blur-[100px]"></div>

    <!-- Theme toggle in top-right corner -->
    <div class="fixed top-4 right-4 sm:top-6 sm:right-6 z-20">
      <button
        type="button"
        @click="globalStore.toggleTheme()"
        class="p-2.5 rounded-xl bg-white/80 dark:bg-slate-900/70 backdrop-blur-xl border border-slate-200/80 dark:border-white/10 text-slate-700 dark:text-slate-200 hover:bg-white dark:hover:bg-slate-800/80 shadow-lg transition"
        :title="globalStore.theme === 'dark' ? 'Включить светлую тему' : 'Включить тёмную тему'"
        aria-label="Переключить тему"
      >
        <svg v-if="globalStore.theme === 'dark'" class="w-5 h-5 text-amber-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M12 3v1m0 16v1m9-9h-1M4 12H3m15.364 6.364l-.707-.707M6.343 6.343l-.707-.707m12.728 0l-.707.707M6.343 17.657l-.707.707M16 12a4 4 0 11-8 0 4 4 0 018 0z" />
        </svg>
        <svg v-else class="w-5 h-5 text-violet-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M20.354 15.354A9 9 0 018.646 3.646 9.003 9.003 0 0012 21a9.003 9.003 0 008.354-5.646z" />
        </svg>
      </button>
    </div>

    <!-- Centered glass login card -->
    <div class="glass-card relative z-10 w-full max-w-md rounded-3xl p-7 sm:p-9 bg-white/80 dark:bg-slate-900/70 backdrop-blur-2xl border border-slate-200/80 dark:border-white/10 shadow-2xl shadow-slate-900/10 dark:shadow-black/50 animate-slide-up">
      <!-- Brand Header -->
      <div class="text-center mb-8">
        <div class="relative inline-flex items-center justify-center mb-4">
          <div class="absolute inset-0 rounded-2xl bg-gradient-to-tr from-violet-600 to-cyan-400 blur-lg opacity-60"></div>
          <div class="relative w-16 h-16 rounded-2xl bg-gradient-to-br from-violet-600 via-indigo-600 to-cyan-500 flex items-center justify-center shadow-xl">
            <svg class="w-9 h-9 text-white" viewBox="0 0 24 24" fill="none" stroke="currentColor">
              <circle cx="12" cy="12" r="3.5" stroke-width="1.8" />
              <ellipse cx="12" cy="12" rx="9.5" ry="4" transform="rotate(-28 12 12)" stroke-width="1.6" />
              <circle cx="18.5" cy="7.5" r="1.2" fill="currentColor" stroke="none" />
            </svg>
          </div>
        </div>
        <h1 class="text-2xl sm:text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
          {{ siteName }}
        </h1>
        <p class="mt-2 text-sm text-slate-600 dark:text-slate-400">
          Приватные групповые видеозвонки и чаты
        </p>
      </div>

      <!-- Error Alert -->
      <div
        v-if="errorMessage"
        class="mb-5 flex items-start gap-3 p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-600 dark:text-rose-300 text-sm"
      >
        <svg class="w-5 h-5 shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
        </svg>
        <span>{{ errorMessage }}</span>
      </div>

      <!-- Login Form -->
      <form @submit.prevent="handleSubmit" class="space-y-5">
        <!-- Display Name -->
        <div>
          <label
            for="nebula-display-name"
            class="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1.5"
          >
            Ваше имя
          </label>
          <div class="relative">
            <span class="pointer-events-none absolute inset-y-0 left-0 pl-3.5 flex items-center text-slate-400">
              <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
              </svg>
            </span>
            <input
              id="nebula-display-name"
              v-model="displayNameInput"
              type="text"
              maxlength="40"
              autocomplete="nickname"
              placeholder="Как вас представить участникам?"
              class="input-field w-full pl-11 pr-4 py-3 rounded-xl bg-white/80 dark:bg-slate-950/60 border border-slate-200 dark:border-white/10 text-slate-900 dark:text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-violet-500/70 focus:border-violet-500 transition"
              :disabled="isSubmitting"
            />
          </div>
        </div>

        <!-- Access Password -->
        <div v-if="requiresPassword">
          <label
            for="nebula-password"
            class="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1.5"
          >
            Пароль доступа
          </label>
          <div class="relative">
            <span class="pointer-events-none absolute inset-y-0 left-0 pl-3.5 flex items-center text-slate-400">
              <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
              </svg>
            </span>
            <input
              id="nebula-password"
              v-model="password"
              :type="showPassword ? 'text' : 'password'"
              autocomplete="current-password"
              placeholder="Введите пароль сервера"
              required
              class="input-field w-full pl-11 pr-12 py-3 rounded-xl bg-white/80 dark:bg-slate-950/60 border border-slate-200 dark:border-white/10 text-slate-900 dark:text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-violet-500/70 focus:border-violet-500 transition"
              :disabled="isSubmitting"
            />
            <button
              type="button"
              @click="showPassword = !showPassword"
              class="absolute inset-y-0 right-0 pr-3.5 flex items-center text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 transition"
              :title="showPassword ? 'Скрыть пароль' : 'Показать пароль'"
              aria-label="Показать или скрыть пароль"
            >
              <svg v-if="showPassword" class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M13.875 18.825A10.05 10.05 0 0112 19c-4.478 0-8.268-2.943-9.543-7a9.97 9.97 0 011.563-3.029m5.858.908a3 3 0 114.243 4.243M9.878 9.878l4.242 4.242M9.88 9.88l-3.29-3.29m7.532 7.532l3.29 3.29M3 3l3.59 3.59m0 0A9.953 9.953 0 0112 5c4.478 0 8.268 2.943 9.543 7a10.025 10.025 0 01-4.132 5.411m0 0L21 21" />
              </svg>
              <svg v-else class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
              </svg>
            </button>
          </div>
        </div>

        <!-- Submit Button -->
        <button
          type="submit"
          :disabled="isSubmitting || (requiresPassword && !password.trim())"
          class="btn-primary w-full py-3.5 px-5 rounded-xl font-semibold text-white bg-gradient-to-r from-violet-600 via-indigo-600 to-cyan-500 hover:from-violet-500 hover:via-indigo-500 hover:to-cyan-400 shadow-lg shadow-violet-600/30 disabled:opacity-50 disabled:cursor-not-allowed transition-all duration-200 flex items-center justify-center gap-2.5"
        >
          <span
            v-if="isSubmitting"
            class="w-5 h-5 rounded-full border-2 border-white/30 border-t-white animate-spin"
          ></span>
          <span>{{ isSubmitting ? 'Выполняем вход...' : 'Войти в пространство' }}</span>
        </button>
      </form>

      <!-- Footer Hint -->
      <div class="mt-6 pt-5 border-t border-slate-200/70 dark:border-white/10 text-center">
        <p class="text-xs text-slate-500 dark:text-slate-400">
          Защищённое P2P-соединение WebRTC · Без регистрации аккаунта
        </p>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useGlobalStore } from '../stores/global'

const router = useRouter()
const route = useRoute()
const globalStore = useGlobalStore()

const displayNameInput = ref(globalStore.displayName || '')
const password = ref('')
const showPassword = ref(false)
const isSubmitting = ref(false)
const errorMessage = ref('')

const siteName = computed(() => globalStore.config?.site_name || 'Nebula')
const requiresPassword = computed(() => globalStore.config?.require_password !== false)

onMounted(async () => {
  await globalStore.loadConfig()
  if (!displayNameInput.value && globalStore.displayName) {
    displayNameInput.value = globalStore.displayName
  }
  if (globalStore.config?.require_password === false) {
    const redirect = typeof route.query.redirect === 'string' ? route.query.redirect : '/'
    router.replace(redirect)
  }
})

const handleSubmit = async () => {
  errorMessage.value = ''
  const trimmedName = displayNameInput.value.trim() || 'Участник'

  if (requiresPassword.value && !password.value.trim()) {
    errorMessage.value = 'Введите пароль доступа'
    return
  }

  isSubmitting.value = true
  try {
    globalStore.setDisplayName(trimmedName)
    const result = await globalStore.login(password.value, trimmedName)

    if (result?.success) {
      const redirect = typeof route.query.redirect === 'string' ? route.query.redirect : '/'
      await router.push(redirect)
    } else {
      errorMessage.value = result?.error || 'Неверный пароль доступа. Попробуйте ещё раз.'
      password.value = ''
    }
  } catch (err) {
    errorMessage.value = err?.message || 'Не удалось подключиться к серверу'
  } finally {
    isSubmitting.value = false
  }
}
</script>
