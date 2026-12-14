<template>
  <div class="min-h-screen nebula-bg text-slate-900 dark:text-slate-100 transition-colors duration-300">
    <router-view />

    <!-- Global Loading Overlay -->
    <Teleport to="body">
      <Transition name="fade">
        <div
          v-if="globalStore.isLoading"
          class="fixed inset-0 z-[70] flex items-center justify-center bg-slate-950/55 backdrop-blur-md p-4"
        >
          <div class="glass-card px-8 py-6 flex flex-col items-center gap-4 max-w-xs w-full text-center">
            <div class="relative w-11 h-11">
              <div
                class="absolute inset-0 rounded-full border-2 border-violet-500/20"
              ></div>
              <div
                class="absolute inset-0 rounded-full border-2 border-transparent border-t-violet-500 border-r-cyan-400 animate-spin"
              ></div>
            </div>
            <p class="text-sm font-medium text-slate-700 dark:text-slate-200">
              {{ globalStore.loadingMessage || 'Загрузка...' }}
            </p>
          </div>
        </div>
      </Transition>
    </Teleport>

    <!-- Global Glass Toast Notifications -->
    <Teleport to="body">
      <div
        class="fixed top-4 right-4 z-[60] flex flex-col gap-2.5 w-[calc(100vw-2rem)] max-w-sm pointer-events-none"
        aria-live="polite"
      >
        <TransitionGroup name="toast">
          <div
            v-for="notification in globalStore.notifications"
            :key="notification.id"
            class="pointer-events-auto glass-panel rounded-2xl px-4 py-3.5 flex items-start gap-3 border overflow-hidden relative"
            :class="toastBorderClass(notification.type)"
          >
            <!-- Accent indicator bar -->
            <span
              class="absolute left-0 top-0 bottom-0 w-1"
              :class="toastAccentClass(notification.type)"
            ></span>

            <!-- Status Icon -->
            <span
              class="mt-0.5 flex-shrink-0 w-6 h-6 rounded-lg flex items-center justify-center"
              :class="toastIconBgClass(notification.type)"
            >
              <!-- Success -->
              <svg
                v-if="notification.type === 'success'"
                class="w-3.5 h-3.5"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M5 13l4 4L19 7" />
              </svg>
              <!-- Error -->
              <svg
                v-else-if="notification.type === 'error'"
                class="w-3.5 h-3.5"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M6 18L18 6M6 6l12 12" />
              </svg>
              <!-- Warning -->
              <svg
                v-else-if="notification.type === 'warning'"
                class="w-3.5 h-3.5"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  stroke-width="2.2"
                  d="M12 9v4m0 4h.01M10.29 3.86L1.82 18a2 2 0 001.71 3h16.94a2 2 0 001.71-3L13.71 3.86a2 2 0 00-3.42 0z"
                />
              </svg>
              <!-- Info -->
              <svg
                v-else
                class="w-3.5 h-3.5"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  stroke-width="2.2"
                  d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
                />
              </svg>
            </span>

            <p class="text-sm font-medium text-slate-800 dark:text-slate-100 leading-snug flex-1 break-words">
              {{ notification.message }}
            </p>

            <button
              type="button"
              @click="globalStore.removeNotification(notification.id)"
              class="flex-shrink-0 p-1 rounded-lg text-slate-400 hover:text-slate-700 dark:hover:text-white hover:bg-slate-200/60 dark:hover:bg-white/10 transition-colors"
              aria-label="Закрыть уведомление"
            >
              <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>
        </TransitionGroup>
      </div>
    </Teleport>
  </div>
</template>

<script setup>
import { onMounted, onUnmounted } from 'vue'
import { useGlobalStore } from './stores/global'

const globalStore = useGlobalStore()

const toastBorderClass = (type) => {
  switch (type) {
    case 'success':
      return 'border-emerald-500/30 dark:border-emerald-400/25'
    case 'error':
      return 'border-rose-500/35 dark:border-rose-400/30'
    case 'warning':
      return 'border-amber-500/35 dark:border-amber-400/30'
    default:
      return 'border-violet-500/30 dark:border-violet-400/25'
  }
}

const toastAccentClass = (type) => {
  switch (type) {
    case 'success':
      return 'bg-emerald-500'
    case 'error':
      return 'bg-rose-500'
    case 'warning':
      return 'bg-amber-500'
    default:
      return 'bg-gradient-to-b from-violet-500 to-cyan-400'
  }
}

const toastIconBgClass = (type) => {
  switch (type) {
    case 'success':
      return 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-400'
    case 'error':
      return 'bg-rose-500/15 text-rose-600 dark:text-rose-400'
    case 'warning':
      return 'bg-amber-500/15 text-amber-600 dark:text-amber-400'
    default:
      return 'bg-violet-500/15 text-violet-600 dark:text-violet-300'
  }
}

const handleOnline = () => globalStore.setNetworkStatus(true)
const handleOffline = () => globalStore.setNetworkStatus(false)

onMounted(() => {
  // Ensure theme is synced to <html>
  globalStore.setTheme(globalStore.theme)
  globalStore.loadConfig()

  window.addEventListener('online', handleOnline)
  window.addEventListener('offline', handleOffline)

  document.body.classList.add('app-loaded')
})

onUnmounted(() => {
  window.removeEventListener('online', handleOnline)
  window.removeEventListener('offline', handleOffline)
})
</script>

<style scoped>
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s ease;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

.toast-enter-active {
  transition: all 0.28s cubic-bezier(0.16, 1, 0.3, 1);
}
.toast-leave-active {
  transition: all 0.2s ease-in;
}
.toast-enter-from {
  opacity: 0;
  transform: translateX(28px) scale(0.96);
}
.toast-leave-to {
  opacity: 0;
  transform: translateX(28px) scale(0.95);
}
.toast-move {
  transition: transform 0.25s ease;
}
</style>
