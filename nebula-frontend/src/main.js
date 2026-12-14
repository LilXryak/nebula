// src/main.js - Nebula Vue 3 entry point
import { createApp } from 'vue'
import { createPinia } from 'pinia'
import router from './router'
import App from './App.vue'
import { apiService } from './services/api'
import './style.css'

const app = createApp(App)
const pinia = createPinia()

app.use(pinia)
app.use(router)

// Pre-warm CSRF cookie without blocking initial render
apiService.initialize().catch((error) => {
  console.warn('Не удалось инициализировать CSRF токен:', error)
})

app.mount('#app')

// Register PWA service worker in production builds
if (import.meta.env.PROD && 'serviceWorker' in navigator) {
  import('virtual:pwa-register')
    .then(({ registerSW }) => {
      registerSW({
        immediate: true,
        onRegisterError(error) {
          console.warn('Ошибка регистрации Service Worker:', error)
        },
      })
    })
    .catch(() => {
      // ignore if virtual:pwa-register unavailable
    })
}

// PWA install prompt helper
let deferredPrompt = null
window.addEventListener('beforeinstallprompt', (e) => {
  e.preventDefault()
  deferredPrompt = e
})

window.addEventListener('appinstalled', () => {
  deferredPrompt = null
})

window.showInstallPrompt = async () => {
  if (!deferredPrompt) return false
  deferredPrompt.prompt()
  const { outcome } = await deferredPrompt.userChoice
  deferredPrompt = null
  return outcome === 'accepted'
}
