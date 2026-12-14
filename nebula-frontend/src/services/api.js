// src/services/api.js - API service layer with CSRF support
import axios from 'axios'

export const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
  withCredentials: true,
})

const getCSRFCookie = () => {
  const name = 'csrftoken'
  if (!document.cookie) return null
  const cookies = document.cookie.split(';')
  for (let i = 0; i < cookies.length; i++) {
    const cookie = cookies[i].trim()
    if (cookie.startsWith(`${name}=`)) {
      return decodeURIComponent(cookie.substring(name.length + 1))
    }
  }
  return null
}

let csrfTokenCache = null
let csrfInitPromise = null

const fetchCsrfToken = async () => {
  try {
    const response = await apiClient.get('/csrf/')
    const token = response.data?.csrfToken || getCSRFCookie()
    if (token) {
      csrfTokenCache = token
      apiClient.defaults.headers.common['X-CSRFToken'] = token
    }
    return token
  } catch (error) {
    console.warn('Не удалось получить CSRF токен:', error)
    return getCSRFCookie()
  }
}

const ensureCSRF = async () => {
  const cookieToken = getCSRFCookie()
  if (cookieToken) {
    csrfTokenCache = cookieToken
    return cookieToken
  }
  if (csrfTokenCache) return csrfTokenCache
  if (!csrfInitPromise) {
    csrfInitPromise = fetchCsrfToken().finally(() => {
      csrfInitPromise = null
    })
  }
  return csrfInitPromise
}

apiClient.interceptors.request.use(
  (config) => {
    if (config.method && !['get', 'head', 'options'].includes(config.method.toLowerCase())) {
      const token = getCSRFCookie() || csrfTokenCache
      if (token) {
        config.headers['X-CSRFToken'] = token
      }
    }
    return config
  },
  (error) => Promise.reject(error),
)

const NON_CSRF_403_CODES = new Set(['PASSCODE_REQUIRED', 'ADMIN_REQUIRED'])

apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const status = error.response?.status
    const errorCode = error.response?.data?.code

    // Retry once on 403 ONLY when it's not an explicit app-level 403
    if (
      status === 403 &&
      !NON_CSRF_403_CODES.has(errorCode) &&
      error.config &&
      !error.config._csrfRetried
    ) {
      error.config._csrfRetried = true
      try {
        const freshToken = await fetchCsrfToken()
        if (freshToken) {
          error.config.headers['X-CSRFToken'] = freshToken
          return apiClient(error.config)
        }
      } catch (retryError) {
        console.warn('Повторный запрос с новым CSRF токеном не удался:', retryError)
      }
    }

    return Promise.reject(error)
  },
)

export const configAPI = {
  getConfig() {
    return apiClient.get('/config/')
  },
  getSettings() {
    return apiClient.get('/settings/')
  },
  async updateSettings(payload) {
    await ensureCSRF()
    return apiClient.patch('/settings/', payload)
  },
}

export const authAPI = {
  async login(password, displayName) {
    await ensureCSRF()
    const body = { password }
    if (displayName && displayName.trim()) {
      body.display_name = displayName.trim()
    }
    return apiClient.post('/auth/login/', body)
  },
  async logout() {
    await ensureCSRF()
    return apiClient.post('/auth/logout/')
  },
  checkAuth() {
    return apiClient.get('/auth/check/')
  },
  async adminLogin(adminPassword) {
    await ensureCSRF()
    return apiClient.post('/auth/admin-login/', { admin_password: adminPassword })
  },
  async adminLogout() {
    await ensureCSRF()
    return apiClient.post('/auth/admin-logout/')
  },
}

export const roomsAPI = {
  listRooms() {
    return apiClient.get('/rooms/')
  },
  lookupRoom(code) {
    return apiClient.get(`/rooms/lookup/${encodeURIComponent(String(code).trim())}/`)
  },
  async createRoom(options = {}) {
    await ensureCSRF()
    return apiClient.post('/rooms/create/', options)
  },
  async joinRoom(roomIdentifier, options = {}) {
    await ensureCSRF()
    const payload = {
      room_identifier: roomIdentifier,
    }
    if (options.passcode !== undefined && options.passcode !== null && options.passcode !== '') {
      payload.passcode = options.passcode
    }
    if (options.display_name) {
      payload.display_name = options.display_name
    }
    return apiClient.post('/rooms/join/', payload)
  },
  getRoom(roomId) {
    return apiClient.get(`/rooms/${roomId}/`)
  },
  getMessages(roomId, params = {}) {
    const query = {}
    if (params.q !== undefined && params.q !== null && String(params.q).trim() !== '') {
      query.q = String(params.q).trim()
    }
    if (params.pinned !== undefined && params.pinned !== null) {
      query.pinned = params.pinned ? 'true' : 'false'
    }
    return apiClient.get(`/rooms/${roomId}/messages/`, { params: query })
  },
  async uploadAttachment(roomId, formData, onProgress) {
    await ensureCSRF()
    return apiClient.post(`/rooms/${roomId}/upload/`, formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
      timeout: 120000,
      onUploadProgress: (progressEvent) => {
        if (typeof onProgress === 'function' && progressEvent.total) {
          const percent = Math.round((progressEvent.loaded * 100) / progressEvent.total)
          onProgress(percent, progressEvent)
        }
      },
    })
  },
  async pinMessage(roomId, messageId) {
    await ensureCSRF()
    return apiClient.post(`/rooms/${roomId}/messages/${messageId}/pin/`)
  },
  async leaveRoom(roomId) {
    await ensureCSRF()
    return apiClient.post(`/rooms/${roomId}/leave/`)
  },
  async deleteRoom(roomId) {
    await ensureCSRF()
    return apiClient.delete(`/rooms/${roomId}/delete/`)
  },
}

export const apiService = {
  async initialize() {
    await ensureCSRF()
  },
  // Config
  getConfig: configAPI.getConfig,
  getSettings: configAPI.getSettings,
  updateSettings: configAPI.updateSettings,
  // Auth
  login: authAPI.login,
  logout: authAPI.logout,
  checkAuth: authAPI.checkAuth,
  adminLogin: authAPI.adminLogin,
  adminLogout: authAPI.adminLogout,
  // Rooms
  listRooms: roomsAPI.listRooms,
  lookupRoom: roomsAPI.lookupRoom,
  createRoom: roomsAPI.createRoom,
  joinRoom: roomsAPI.joinRoom,
  getRoom: roomsAPI.getRoom,
  getRoomInfo: roomsAPI.getRoom,
  getMessages: roomsAPI.getMessages,
  uploadAttachment: roomsAPI.uploadAttachment,
  pinMessage: roomsAPI.pinMessage,
  leaveRoom: roomsAPI.leaveRoom,
  deleteRoom: roomsAPI.deleteRoom,
  // System
  healthCheck() {
    return apiClient.get('/health/')
  },
}

export const apiUtils = {
  getErrorMessage(error, fallback = 'Произошла непредвиденная ошибка') {
    if (error?.response?.data?.error) {
      return error.response.data.error
    }
    if (error?.response?.data?.detail) {
      return error.response.data.detail
    }
    if (error?.response?.data?.message) {
      return error.response.data.message
    }
    if (!error?.response && error?.message) {
      return 'Нет соединения с сервером'
    }
    return error?.message || fallback
  },
  isNetworkError(error) {
    return !error?.response || error?.code === 'ERR_NETWORK'
  },
  isAuthError(error) {
    return error?.response?.status === 401
  },
  isPasscodeError(error) {
    return (
      error?.response?.status === 403 &&
      error?.response?.data?.code === 'PASSCODE_REQUIRED'
    )
  },
  isAdminRequiredError(error) {
    return (
      error?.response?.status === 403 &&
      error?.response?.data?.code === 'ADMIN_REQUIRED'
    )
  },
}
