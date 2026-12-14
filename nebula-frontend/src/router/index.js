// src/router/index.js - Vue Router configuration for Nebula (Workspace + Guest Join)
import { createRouter, createWebHistory } from 'vue-router'
import { useGlobalStore } from '../stores/global'
import { useRoomsStore } from '../stores/rooms'

const LoginForm = () => import('../components/LoginForm.vue')
const Dashboard = () => import('../components/Dashboard.vue')
const JoinRoom = () => import('../components/JoinRoom.vue')
const VideoCall = () => import('../components/VideoCall.vue')
const NotFound = () => import('../components/NotFound.vue')

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: LoginForm,
    meta: {
      requiresAuth: false,
      hideForAuth: true,
      title: 'Вход',
    },
  },
  {
    path: '/',
    name: 'Dashboard',
    component: Dashboard,
    meta: {
      requiresAuth: true,
      title: 'Рабочее пространство',
    },
  },
  {
    path: '/join/:code',
    name: 'JoinRoom',
    component: JoinRoom,
    props: (route) => ({
      code: route.params.code,
      shortCode: route.params.code,
    }),
    meta: {
      requiresAuth: false, // Guest links work without server password!
      title: 'Подключение к комнате',
    },
  },
  {
    path: '/room/:roomId',
    name: 'Room',
    component: VideoCall,
    props: true,
    meta: {
      requiresAuth: true,
      allowGuest: true,
      fullScreen: true,
      title: 'Комната',
    },
  },
  {
    path: '/call/:roomId',
    name: 'VideoCall',
    component: VideoCall,
    props: true,
    meta: {
      requiresAuth: true,
      allowGuest: true,
      fullScreen: true,
      title: 'Видеозвонок',
    },
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'NotFound',
    component: NotFound,
    meta: {
      requiresAuth: false,
      title: 'Страница не найдена',
    },
  },
]

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes,
  scrollBehavior(to, from, savedPosition) {
    if (savedPosition) return savedPosition
    if (to.hash) return { el: to.hash, behavior: 'smooth' }
    if (to.name !== from.name) return { top: 0 }
    return {}
  },
})

router.beforeEach(async (to, from, next) => {
  const globalStore = useGlobalStore()
  const roomsStore = useRoomsStore()

  // Always ensure server config is loaded first
  if (!globalStore.isConfigLoaded) {
    await globalStore.loadConfig()
  }

  const siteName = globalStore.config?.site_name || 'Nebula'
  document.title = to.meta?.title ? `${to.meta.title} — ${siteName}` : siteName

  const passwordRequired = globalStore.config?.require_password !== false

  if (!passwordRequired) {
    // Password-free mode: auto-establish session and skip /login
    if (!globalStore.isAuthenticated) {
      await globalStore.checkAuth()
      if (!globalStore.isAuthenticated) {
        globalStore.setAuthenticated(true)
      }
    }
    if (to.name === 'Login') {
      const target = typeof to.query.redirect === 'string' ? to.query.redirect : '/'
      next(target)
      return
    }
  } else {
    // Password-protected mode
    if (to.meta.requiresAuth && !globalStore.isAuthenticated) {
      // Allow guest session on /room/:roomId and /call/:roomId
      const roomId = to.params?.roomId
      if (to.meta.allowGuest && roomId) {
        if (roomsStore.isGuestAllowed(roomId)) {
          next()
          return
        }
        // Check server session first; if still unauthenticated, check if room allows guest entry
        await globalStore.checkAuth()
        if (globalStore.isAuthenticated) {
          next()
          return
        }
        const lookup = await roomsStore.lookupRoom(roomId)
        if (lookup.success && lookup.room?.allow_guest_join) {
          // Redirect guest via JoinRoom pre-lobby so they can enter display name & passcode if needed
          next({ name: 'JoinRoom', params: { code: lookup.room.short_code || roomId } })
          return
        }
      } else {
        await globalStore.checkAuth()
      }

      if (!globalStore.isAuthenticated) {
        const query = to.fullPath && to.fullPath !== '/' ? { redirect: to.fullPath } : {}
        next({ name: 'Login', query })
        return
      }
    }

    if (to.meta.hideForAuth && globalStore.isAuthenticated) {
      const target = typeof to.query.redirect === 'string' ? to.query.redirect : '/'
      next(target)
      return
    }
  }

  if (to.name === 'Dashboard') {
    roomsStore.loadHistory()
  }

  next()
})

router.onError((error) => {
  console.error('Ошибка маршрутизации:', error)
  const globalStore = useGlobalStore()
  globalStore.setLoading(false)
  globalStore.addNotification('Не удалось загрузить страницу. Попробуйте обновить.', 'error', 5000)
})

export const navigationHelpers = {
  goToRoom(identifier, { replace = false } = {}) {
    const uuidPattern = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i
    const route = uuidPattern.test(String(identifier))
      ? { name: 'Room', params: { roomId: identifier } }
      : { name: 'JoinRoom', params: { code: identifier } }
    return replace ? router.replace(route) : router.push(route)
  },
  goBack(fallback = { name: 'Dashboard' }) {
    if (window.history.length > 1) {
      router.go(-1)
    } else {
      router.push(fallback)
    }
  },
}

export { routes }
export default router
