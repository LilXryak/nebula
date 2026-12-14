// src/stores/rooms.js - Hybrid Room Management (Permanent Channels + Temporary Guest Rooms + Live Lobby WS)
import { defineStore } from 'pinia'
import { ref, computed, markRaw } from 'vue'
import { roomsAPI, apiUtils } from '../services/api'
import { useGlobalStore } from './global'

const HISTORY_STORAGE_KEY = 'nebula_room_history'
const GUEST_ROOMS_STORAGE_KEY = 'nebula_guest_rooms'

function extractRoomIdentifier(rawInput) {
  if (!rawInput || typeof rawInput !== 'string') return ''
  const cleaned = rawInput.trim()

  const joinMatch = cleaned.match(/\/join\/([A-Za-z0-9_-]+)/i)
  if (joinMatch) return joinMatch[1]

  const roomMatch = cleaned.match(/\/(?:room|call)\/([A-Za-z0-9_-]+)/i)
  if (roomMatch) return roomMatch[1]

  return cleaned
}

function loadGuestRooms() {
  try {
    const raw = sessionStorage.getItem(GUEST_ROOMS_STORAGE_KEY)
    const parsed = raw ? JSON.parse(raw) : []
    return Array.isArray(parsed) ? parsed : []
  } catch {
    return []
  }
}

export const useRoomsStore = defineStore('rooms', () => {
  const globalStore = useGlobalStore()

  // State
  const currentRoom = ref(null)
  const publicRooms = ref([])
  const permanentChats = ref([])
  const permanentVoices = ref([])
  const temporaryRooms = ref([])
  const roomHistory = ref([])
  const guestAllowedRooms = ref(loadGuestRooms())
  const isCreatingRoom = ref(false)
  const isJoiningRoom = ref(false)
  const isLoadingRooms = ref(false)
  const lobbyConnected = ref(false)

  // Internal lobby WS & polling handles
  let lobbySocket = null
  let lobbyIntentionalClose = false
  let lobbyReconnectAttempts = 0
  let lobbyReconnectTimer = null
  let lobbyPollTimer = null
  let lobbyRefreshDebounce = null

  // Computed
  const hasActiveRoom = computed(() => currentRoom.value !== null)
  const currentRoomId = computed(() => currentRoom.value?.room_id || null)
  const currentRoomCode = computed(() => currentRoom.value?.short_code || null)

  // Guest session tracking
  const markGuestAllowed = (roomId) => {
    if (!roomId) return
    if (!guestAllowedRooms.value.includes(roomId)) {
      guestAllowedRooms.value.push(roomId)
      try {
        sessionStorage.setItem(GUEST_ROOMS_STORAGE_KEY, JSON.stringify(guestAllowedRooms.value))
      } catch {
        // ignore
      }
    }
  }

  const isGuestAllowed = (roomId) => {
    if (!roomId) return false
    return (
      currentRoom.value?.room_id === roomId ||
      guestAllowedRooms.value.includes(roomId)
    )
  }

  // Storage helpers
  const saveHistoryToStorage = () => {
    try {
      localStorage.setItem(HISTORY_STORAGE_KEY, JSON.stringify(roomHistory.value))
    } catch (error) {
      console.warn('Не удалось сохранить историю комнат:', error)
    }
  }

  const loadHistory = () => {
    try {
      const saved = localStorage.getItem(HISTORY_STORAGE_KEY)
      if (!saved) {
        roomHistory.value = []
        return
      }
      const parsed = JSON.parse(saved)
      if (Array.isArray(parsed)) {
        roomHistory.value = parsed
          .filter((entry) => entry && entry.room_id && entry.short_code)
          .slice(0, 20)
      }
    } catch (error) {
      console.warn('Не удалось загрузить историю комнат:', error)
      roomHistory.value = []
    }
  }

  const addToHistory = (roomData) => {
    if (!roomData?.room_id || !roomData?.short_code) return

    const entry = {
      room_id: roomData.room_id,
      short_code: roomData.short_code,
      name: roomData.name || '',
      room_type: roomData.room_type || 'video',
      is_public: Boolean(roomData.is_public),
      is_permanent: Boolean(roomData.is_permanent),
      allow_guest_join: roomData.allow_guest_join !== undefined ? Boolean(roomData.allow_guest_join) : true,
      has_passcode: Boolean(roomData.has_passcode),
      max_participants: roomData.max_participants || 12,
      room_url: roomData.room_url || `${window.location.origin}/join/${roomData.short_code}`,
      joined_at: roomData.joined_at || new Date().toISOString(),
    }

    roomHistory.value = [
      entry,
      ...roomHistory.value.filter((item) => item.room_id !== entry.room_id),
    ].slice(0, 20)

    saveHistoryToStorage()
  }

  const clearHistory = () => {
    roomHistory.value = []
    try {
      localStorage.removeItem(HISTORY_STORAGE_KEY)
    } catch {
      // ignore
    }
  }

  // API Actions
  const fetchPublicRooms = async ({ silent = false } = {}) => {
    try {
      if (!silent) {
        isLoadingRooms.value = true
      }
      const response = await roomsAPI.listRooms()
      const data = response.data || {}

      const allRooms = Array.isArray(data)
        ? data
        : Array.isArray(data.rooms)
          ? data.rooms
          : []

      publicRooms.value = allRooms

      permanentChats.value = Array.isArray(data.permanent_chats)
        ? data.permanent_chats
        : allRooms.filter((r) => r.is_permanent && r.room_type === 'chat')

      permanentVoices.value = Array.isArray(data.permanent_voices)
        ? data.permanent_voices
        : allRooms.filter(
            (r) => r.is_permanent && (r.room_type === 'voice' || r.room_type === 'video'),
          )

      temporaryRooms.value = Array.isArray(data.temporary_rooms)
        ? data.temporary_rooms
        : allRooms.filter((r) => !r.is_permanent)

      return publicRooms.value
    } catch (error) {
      console.warn('Не удалось загрузить список комнат:', error)
      return publicRooms.value
    } finally {
      if (!silent) {
        isLoadingRooms.value = false
      }
    }
  }

  const lookupRoom = async (code) => {
    const cleanCode = extractRoomIdentifier(code)
    if (!cleanCode) {
      return { success: false, error: 'Не указан код комнаты' }
    }
    try {
      const response = await roomsAPI.lookupRoom(cleanCode)
      return { success: true, room: response.data }
    } catch (error) {
      const errorMessage = apiUtils.getErrorMessage(error, 'Комната не найдена')
      return { success: false, error: errorMessage, status: error.response?.status }
    }
  }

  const createRoom = async (options = {}) => {
    try {
      isCreatingRoom.value = true
      const isPermanent = Boolean(options.is_permanent)
      const roomType = ['chat', 'voice', 'video'].includes(options.room_type)
        ? options.room_type
        : 'video'

      const payload = {
        name: options.name?.trim() || '',
        room_type: roomType,
        max_participants:
          Number(options.max_participants) || globalStore.config.default_max_participants || 12,
        is_permanent: isPermanent,
        is_public: options.is_public !== undefined ? Boolean(options.is_public) : isPermanent,
        allow_guest_join:
          options.allow_guest_join !== undefined
            ? Boolean(options.allow_guest_join)
            : !isPermanent,
      }
      if (options.passcode && options.passcode.trim()) {
        payload.passcode = options.passcode.trim()
      }

      const response = await roomsAPI.createRoom(payload)
      const roomData = response.data

      currentRoom.value = {
        ...roomData,
        room_url: `${window.location.origin}/join/${roomData.short_code}`,
        created_at: roomData.created_at || new Date().toISOString(),
      }

      addToHistory(currentRoom.value)
      fetchPublicRooms({ silent: true })

      const typeLabel =
        roomType === 'chat'
          ? 'Чат создан'
          : roomType === 'voice'
            ? 'Голосовой канал создан'
            : 'Комната создана'
      globalStore.addNotification(typeLabel, 'success', 3000)

      return { success: true, room: currentRoom.value }
    } catch (error) {
      const errorMessage = apiUtils.getErrorMessage(error, 'Не удалось создать комнату')
      globalStore.addNotification(errorMessage, 'error', 5000)
      return { success: false, error: errorMessage }
    } finally {
      isCreatingRoom.value = false
    }
  }

  const joinRoom = async (roomIdentifier, options = {}) => {
    try {
      isJoiningRoom.value = true
      const cleanIdentifier = extractRoomIdentifier(roomIdentifier)
      if (!cleanIdentifier) {
        return { success: false, error: 'Укажите код или ссылку комнаты' }
      }

      const displayName = options.display_name || globalStore.displayName
      const response = await roomsAPI.joinRoom(cleanIdentifier, {
        passcode: options.passcode,
        display_name: displayName,
      })

      const roomData = response.data
      currentRoom.value = {
        ...roomData,
        room_url: `${window.location.origin}/join/${roomData.short_code}`,
        joined_at: new Date().toISOString(),
      }

      if (roomData.is_guest || !globalStore.isAuthenticated) {
        markGuestAllowed(roomData.room_id)
      }

      addToHistory(currentRoom.value)
      return { success: true, room: currentRoom.value }
    } catch (error) {
      const status = error.response?.status
      const code = error.response?.data?.code
      const errorMessage = apiUtils.getErrorMessage(error, 'Не удалось войти в комнату')

      if (status === 403 || code === 'PASSCODE_REQUIRED') {
        return {
          success: false,
          error: errorMessage,
          code: 'PASSCODE_REQUIRED',
        }
      }

      globalStore.addNotification(errorMessage, 'error', 5000)
      return { success: false, error: errorMessage, code: code || null }
    } finally {
      isJoiningRoom.value = false
    }
  }

  const getRoomInfo = async (roomId) => {
    try {
      const response = await roomsAPI.getRoom(roomId)
      return { success: true, room: response.data }
    } catch (error) {
      const errorMessage = apiUtils.getErrorMessage(error, 'Комната не найдена')
      return { success: false, error: errorMessage }
    }
  }

  const leaveRoom = async (roomId) => {
    try {
      const targetId = roomId || currentRoom.value?.room_id
      if (targetId) {
        await roomsAPI.leaveRoom(targetId)
      }
      if (!roomId || currentRoom.value?.room_id === roomId) {
        currentRoom.value = null
      }
      return { success: true }
    } catch (error) {
      console.warn('Ошибка при выходе из комнаты:', error)
      if (!roomId || currentRoom.value?.room_id === roomId) {
        currentRoom.value = null
      }
      return {
        success: false,
        error: apiUtils.getErrorMessage(error, 'Не удалось выйти из комнаты'),
      }
    }
  }

  const deleteRoom = async (roomId) => {
    try {
      await roomsAPI.deleteRoom(roomId)
      if (currentRoom.value?.room_id === roomId) {
        currentRoom.value = null
      }
      publicRooms.value = publicRooms.value.filter((r) => r.room_id !== roomId)
      permanentChats.value = permanentChats.value.filter((r) => r.room_id !== roomId)
      permanentVoices.value = permanentVoices.value.filter((r) => r.room_id !== roomId)
      temporaryRooms.value = temporaryRooms.value.filter((r) => r.room_id !== roomId)
      roomHistory.value = roomHistory.value.filter((r) => r.room_id !== roomId)
      saveHistoryToStorage()

      globalStore.addNotification('Комната удалена', 'info', 3000)
      return { success: true }
    } catch (error) {
      const errorMessage = apiUtils.getErrorMessage(error, 'Не удалось удалить комнату')
      globalStore.addNotification(errorMessage, 'error', 5000)
      return { success: false, error: errorMessage }
    }
  }

  const getRecentRooms = (limit = 6) => {
    return roomHistory.value.slice(0, limit)
  }

  // Live Lobby WebSocket (/ws/lobby/) + 10s fallback polling
  const scheduleLobbyRefresh = () => {
    if (lobbyRefreshDebounce) clearTimeout(lobbyRefreshDebounce)
    lobbyRefreshDebounce = setTimeout(() => {
      lobbyRefreshDebounce = null
      fetchPublicRooms({ silent: true })
    }, 150)
  }

  const openLobbySocket = () => {
    if (
      lobbySocket &&
      (lobbySocket.readyState === WebSocket.OPEN || lobbySocket.readyState === WebSocket.CONNECTING)
    ) {
      return
    }

    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    const wsHost = import.meta.env.VITE_WS_HOST || window.location.host
    const wsUrl = `${protocol}//${wsHost}/ws/lobby/`

    try {
      const ws = new WebSocket(wsUrl)
      lobbySocket = markRaw(ws)

      ws.onopen = () => {
        lobbyConnected.value = true
        lobbyReconnectAttempts = 0
      }

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data)
          if (data.type === 'rooms_updated' || data.type === 'lobby_update') {
            scheduleLobbyRefresh()
          }
        } catch {
          // ignore malformed event
        }
      }

      ws.onerror = () => {
        // onclose handles reconnect
      }

      ws.onclose = () => {
        lobbyConnected.value = false
        lobbySocket = null
        if (lobbyIntentionalClose) return

        lobbyReconnectAttempts += 1
        const delay = Math.min(15000, 1000 * Math.pow(2, Math.min(lobbyReconnectAttempts - 1, 4)))
        lobbyReconnectTimer = setTimeout(() => {
          if (!lobbyIntentionalClose) {
            openLobbySocket()
          }
        }, delay)
      }
    } catch (error) {
      console.warn('Не удалось подключиться к /ws/lobby/:', error)
    }
  }

  const connectLobby = () => {
    lobbyIntentionalClose = false
    fetchPublicRooms()
    openLobbySocket()

    if (!lobbyPollTimer) {
      lobbyPollTimer = setInterval(() => {
        if (!lobbyIntentionalClose) {
          fetchPublicRooms({ silent: true })
        }
      }, 10000)
    }
  }

  const disconnectLobby = () => {
    lobbyIntentionalClose = true
    lobbyConnected.value = false

    if (lobbyReconnectTimer) {
      clearTimeout(lobbyReconnectTimer)
      lobbyReconnectTimer = null
    }
    if (lobbyPollTimer) {
      clearInterval(lobbyPollTimer)
      lobbyPollTimer = null
    }
    if (lobbyRefreshDebounce) {
      clearTimeout(lobbyRefreshDebounce)
      lobbyRefreshDebounce = null
    }
    if (lobbySocket) {
      try {
        lobbySocket.onopen = null
        lobbySocket.onmessage = null
        lobbySocket.onerror = null
        lobbySocket.onclose = null
        lobbySocket.close(1000, 'Lobby closed')
      } catch {
        // ignore
      }
      lobbySocket = null
    }
  }

  loadHistory()

  return {
    // State
    currentRoom,
    publicRooms,
    permanentChats,
    permanentVoices,
    temporaryRooms,
    roomHistory,
    guestAllowedRooms,
    isCreatingRoom,
    isJoiningRoom,
    isLoadingRooms,
    lobbyConnected,

    // Computed
    hasActiveRoom,
    currentRoomId,
    currentRoomCode,

    // Actions
    fetchPublicRooms,
    lookupRoom,
    createRoom,
    joinRoom,
    getRoomInfo,
    leaveRoom,
    deleteRoom,
    addToHistory,
    loadHistory,
    clearHistory,
    getRecentRooms,
    markGuestAllowed,
    isGuestAllowed,
    connectLobby,
    disconnectLobby,
  }
})
