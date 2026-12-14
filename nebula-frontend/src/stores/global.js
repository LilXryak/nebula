// src/stores/global.js - Global application state management (Nebula Cosmic Glass)
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { configAPI, authAPI, apiUtils } from '../services/api'
import { setSoundsEnabled } from '../services/sounds'

const THEME_STORAGE_KEY = 'nebula_theme'
const DISPLAY_NAME_KEY = 'nebula_display_name'
const AVATAR_COLOR_KEY = 'nebula_avatar_color'
const SOUND_STORAGE_KEY = 'nebula_sound_enabled'

const AVATAR_PALETTE = [
  '#7c3aed',
  '#06b6d4',
  '#ec4899',
  '#10b981',
  '#f59e0b',
  '#3b82f6',
  '#8b5cf6',
  '#14b8a6',
  '#f43f5e',
  '#6366f1',
]

function loadStoredTheme() {
  try {
    const saved = localStorage.getItem(THEME_STORAGE_KEY)
    return saved === 'light' ? 'light' : 'dark'
  } catch {
    return 'dark'
  }
}

function loadStoredSoundEnabled() {
  try {
    return localStorage.getItem(SOUND_STORAGE_KEY) !== 'false'
  } catch {
    return true
  }
}

function loadStoredDisplayName() {
  try {
    const saved = localStorage.getItem(DISPLAY_NAME_KEY)
    return saved && saved.trim() ? saved.trim() : 'Участник'
  } catch {
    return 'Участник'
  }
}

function loadOrCreateAvatarColor() {
  try {
    const saved = localStorage.getItem(AVATAR_COLOR_KEY)
    if (saved && /^#[0-9a-fA-F]{6}$/.test(saved)) {
      return saved
    }
    const randomColor = AVATAR_PALETTE[Math.floor(Math.random() * AVATAR_PALETTE.length)]
    localStorage.setItem(AVATAR_COLOR_KEY, randomColor)
    return randomColor
  } catch {
    return AVATAR_PALETTE[0]
  }
}

function applyThemeToDOM(themeValue) {
  if (typeof document === 'undefined') return
  const isDark = themeValue === 'dark'
  document.documentElement.classList.toggle('dark', isDark)
  document.documentElement.style.colorScheme = isDark ? 'dark' : 'light'

  const metaTheme = document.querySelector('meta[name="theme-color"]')
  if (metaTheme) {
    metaTheme.setAttribute('content', isDark ? '#070913' : '#f4f6fc')
  }
}

export const useGlobalStore = defineStore('global', () => {
  // State
  const isAuthenticated = ref(false)
  const isAdmin = ref(false)
  const isLoading = ref(false)
  const loadingMessage = ref('')
  const notifications = ref([])
  const theme = ref(loadStoredTheme())
  const soundEnabled = ref(loadStoredSoundEnabled())
  const isOnline = ref(typeof navigator !== 'undefined' ? navigator.onLine : true)
  const displayName = ref(loadStoredDisplayName())
  const avatarColor = ref(loadOrCreateAvatarColor())
  const config = ref({
    site_name: 'Nebula',
    require_password: true,
    default_max_participants: 12,
    allow_public_rooms: true,
    room_expiry_hours: 24,
    max_upload_mb: 20,
    ice_servers: [],
  })
  const isConfigLoaded = ref(false)

  // Apply initial theme & sound preference immediately
  applyThemeToDOM(theme.value)
  setSoundsEnabled(soundEnabled.value)

  // Computed
  const isDarkMode = computed(() => theme.value === 'dark')
  const canUseApp = computed(() => isAuthenticated.value && isOnline.value)

  // Deduplicate concurrent config loads
  let configLoadPromise = null

  // Actions
  const setAuthenticated = (value) => {
    isAuthenticated.value = Boolean(value)
  }

  const setLoading = (loading, message = '') => {
    isLoading.value = Boolean(loading)
    loadingMessage.value = loading ? message : ''
  }

  const addNotification = (message, type = 'info', duration = 4500) => {
    const id = `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`
    notifications.value.push({ id, message, type })

    if (notifications.value.length > 5) {
      notifications.value.shift()
    }

    if (duration > 0) {
      setTimeout(() => {
        removeNotification(id)
      }, duration)
    }

    return id
  }

  const removeNotification = (id) => {
    const index = notifications.value.findIndex((n) => n.id === id)
    if (index > -1) {
      notifications.value.splice(index, 1)
    }
  }

  const clearNotifications = () => {
    notifications.value = []
  }

  const setTheme = (newTheme) => {
    const normalized = newTheme === 'light' ? 'light' : 'dark'
    theme.value = normalized
    applyThemeToDOM(normalized)
    try {
      localStorage.setItem(THEME_STORAGE_KEY, normalized)
    } catch {
      // ignore
    }
  }

  const toggleTheme = () => {
    setTheme(theme.value === 'dark' ? 'light' : 'dark')
  }

  const setDarkMode = (dark) => {
    setTheme(dark ? 'dark' : 'light')
  }

  const setSoundEnabled = (enabled) => {
    soundEnabled.value = Boolean(enabled)
    setSoundsEnabled(soundEnabled.value)
    try {
      localStorage.setItem(SOUND_STORAGE_KEY, String(soundEnabled.value))
    } catch {
      // ignore
    }
  }

  const toggleSound = () => {
    setSoundEnabled(!soundEnabled.value)
    addNotification(
      soundEnabled.value ? 'Звуковые уведомления включены' : 'Звуковые уведомления отключены',
      'info',
      2200,
    )
    return soundEnabled.value
  }

  const setDisplayName = (name) => {
    const cleaned = typeof name === 'string' && name.trim() ? name.trim().slice(0, 60) : 'Участник'
    displayName.value = cleaned
    try {
      localStorage.setItem(DISPLAY_NAME_KEY, cleaned)
    } catch {
      // ignore
    }
  }

  const setAvatarColor = (color) => {
    if (color && /^#[0-9a-fA-F]{6}$/.test(color)) {
      avatarColor.value = color
      try {
        localStorage.setItem(AVATAR_COLOR_KEY, color)
      } catch {
        // ignore
      }
    }
  }

  const setNetworkStatus = (online) => {
    isOnline.value = Boolean(online)
    if (online) {
      addNotification('Соединение с интернетом восстановлено', 'success', 3000)
    } else {
      addNotification('Потеряно соединение с интернетом', 'error', 0)
    }
  }

  const loadConfig = async (force = false) => {
    if (isConfigLoaded.value && !force) {
      return config.value
    }
    if (configLoadPromise && !force) {
      return configLoadPromise
    }

    configLoadPromise = (async () => {
      try {
        const response = await configAPI.getConfig()
        const data = response.data || {}
        config.value = {
          site_name: data.site_name || 'Nebula',
          require_password:
            data.require_password !== undefined ? Boolean(data.require_password) : true,
          default_max_participants: Number(data.default_max_participants) || 12,
          allow_public_rooms:
            data.allow_public_rooms !== undefined ? Boolean(data.allow_public_rooms) : true,
          room_expiry_hours: Number(data.room_expiry_hours) || 24,
          max_upload_mb: Number(data.max_upload_mb) || 20,
          ice_servers: Array.isArray(data.ice_servers) ? data.ice_servers : [],
        }
        isConfigLoaded.value = true
      } catch (error) {
        console.warn('Не удалось загрузить конфигурацию сервера:', error)
        isConfigLoaded.value = true
      } finally {
        configLoadPromise = null
      }
      return config.value
    })()

    return configLoadPromise
  }

  const getSettings = async () => {
    try {
      const response = await configAPI.getSettings()
      return { success: true, data: response.data }
    } catch (error) {
      const status = error?.response?.status
      const code = error?.response?.data?.code
      const errorMessage = apiUtils.getErrorMessage(error, 'Не удалось загрузить настройки')
      if (status === 403 || code === 'ADMIN_REQUIRED') {
        isAdmin.value = false
        return { success: false, code: 'ADMIN_REQUIRED', error: errorMessage }
      }
      return { success: false, code: code || null, error: errorMessage }
    }
  }

  const updateSettings = async (payload) => {
    try {
      const response = await configAPI.updateSettings(payload)
      const data = response.data || {}
      await loadConfig(true)
      addNotification('Настройки сервера сохранены', 'success', 3500)
      return { success: true, data }
    } catch (error) {
      const status = error?.response?.status
      const code = error?.response?.data?.code
      const errorMessage = apiUtils.getErrorMessage(error, 'Не удалось сохранить настройки')
      if (status === 403 || code === 'ADMIN_REQUIRED') {
        isAdmin.value = false
        addNotification(errorMessage, 'warning', 4500)
        return { success: false, code: 'ADMIN_REQUIRED', error: errorMessage }
      }
      addNotification(errorMessage, 'error', 5000)
      return { success: false, code: code || null, error: errorMessage }
    }
  }

  const checkAuth = async () => {
    try {
      const response = await authAPI.checkAuth()
      const data = response.data || {}
      isAuthenticated.value = Boolean(data.authenticated)
      isAdmin.value = Boolean(data.is_admin)

      if (data.require_password !== undefined) {
        config.value.require_password = Boolean(data.require_password)
      }
      if (data.display_name && displayName.value === 'Участник') {
        setDisplayName(data.display_name)
      }

      return isAuthenticated.value
    } catch (error) {
      console.warn('Ошибка проверки аутентификации:', error)
      isAuthenticated.value = false
      isAdmin.value = false
      return false
    }
  }

  const login = async (password, nameInput) => {
    try {
      setLoading(true, 'Выполняется вход...')
      if (nameInput && nameInput.trim()) {
        setDisplayName(nameInput)
      }
      const response = await authAPI.login(password, displayName.value)
      if (response.data?.success) {
        isAuthenticated.value = true
        if (response.data.is_admin !== undefined) {
          isAdmin.value = Boolean(response.data.is_admin)
        }
        addNotification(
          'Добро пожаловать в ' + (config.value.site_name || 'Nebula'),
          'success',
          3000,
        )
        return { success: true }
      }
      const fallbackError = response.data?.error || 'Неверный пароль'
      return { success: false, error: fallbackError }
    } catch (error) {
      const errorMessage = apiUtils.getErrorMessage(error, 'Ошибка входа')
      addNotification(errorMessage, 'error', 5000)
      return { success: false, error: errorMessage }
    } finally {
      setLoading(false)
    }
  }

  const logout = async () => {
    try {
      await authAPI.logout()
    } catch (error) {
      console.warn('Ошибка при выходе:', error)
    } finally {
      isAuthenticated.value = false
      isAdmin.value = false
      addNotification('Вы вышли из системы', 'info', 3000)
    }
  }

  const adminLogin = async (adminPassword) => {
    try {
      const response = await authAPI.adminLogin(adminPassword)
      if (response.data?.success) {
        isAdmin.value = true
        addNotification('Доступ администратора открыт', 'success', 3000)
        return { success: true }
      }
      return { success: false, error: response.data?.error || 'Неверный пароль администратора' }
    } catch (error) {
      const errorMessage = apiUtils.getErrorMessage(error, 'Неверный пароль администратора')
      return { success: false, error: errorMessage }
    }
  }

  const adminLogout = async () => {
    try {
      await authAPI.adminLogout()
    } catch (error) {
      console.warn('Ошибка выхода администратора:', error)
    } finally {
      isAdmin.value = false
      addNotification('Сессия администратора завершена', 'info', 2500)
    }
  }

  return {
    // State
    isAuthenticated,
    isAdmin,
    isLoading,
    loadingMessage,
    notifications,
    theme,
    soundEnabled,
    isOnline,
    displayName,
    avatarColor,
    config,
    isConfigLoaded,

    // Computed
    isDarkMode,
    canUseApp,

    // Actions
    loadConfig,
    getSettings,
    updateSettings,
    setTheme,
    toggleTheme,
    setDarkMode,
    setSoundEnabled,
    toggleSound,
    setDisplayName,
    setAvatarColor,
    setAuthenticated,
    setNetworkStatus,
    login,
    logout,
    adminLogin,
    adminLogout,
    checkAuth,
    checkAuthentication: checkAuth,
    addNotification,
    removeNotification,
    clearNotifications,
    setLoading,
  }
})
