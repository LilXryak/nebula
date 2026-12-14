// src/stores/webrtc.js - Multi-party WebRTC Mesh + Decoupled Voice/Chat Engine + Discord Audio Features
import { defineStore } from 'pinia'
import { ref, computed, markRaw } from 'vue'
import { useGlobalStore } from './global'
import { roomsAPI, apiUtils } from '../services/api'
import { mediaService } from '../services/media'
import {
  playMessageSound,
  playJoinSound,
  playLeaveSound,
  playMuteSound,
  playPttSound,
} from '../services/sounds'

const PARTICIPANT_ID_KEY = 'nebula_participant_id'
const VOLUMES_STORAGE_KEY = 'nebula_participant_volumes'
const PTT_ENABLED_KEY = 'nebula_ptt_enabled'
const PTT_KEY_STORAGE_KEY = 'nebula_ptt_key'

const DEFAULT_STUN_SERVERS = [
  { urls: 'stun:stun.l.google.com:19302' },
  { urls: 'stun:stun1.l.google.com:19302' },
]

function getOrCreateParticipantId() {
  try {
    const existing = sessionStorage.getItem(PARTICIPANT_ID_KEY)
    if (existing) return existing
    const id =
      typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function'
        ? crypto.randomUUID()
        : `p-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 10)}`
    sessionStorage.setItem(PARTICIPANT_ID_KEY, id)
    return id
  } catch {
    return `p-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 10)}`
  }
}

function loadStoredVolumes() {
  try {
    const raw = localStorage.getItem(VOLUMES_STORAGE_KEY)
    const parsed = raw ? JSON.parse(raw) : {}
    return parsed && typeof parsed === 'object' ? parsed : {}
  } catch {
    return {}
  }
}

function loadStoredBool(key, fallback = false) {
  try {
    const raw = localStorage.getItem(key)
    if (raw === null) return fallback
    return raw === 'true'
  } catch {
    return fallback
  }
}

function loadStoredString(key, fallback) {
  try {
    return localStorage.getItem(key) || fallback
  } catch {
    return fallback
  }
}

function normalizeParticipant(raw, existing = null) {
  const id = raw.participant_id || raw.id
  const incomingState = raw.media_state || raw.state || {}
  const prevState = existing?.media_state || {}

  return {
    id,
    participant_id: id,
    display_name: raw.display_name || existing?.display_name || 'Участник',
    avatar_color: raw.avatar_color || existing?.avatar_color || '#7c3aed',
    media_state: {
      audio:
        incomingState.audio !== undefined
          ? Boolean(incomingState.audio)
          : Boolean(prevState.audio),
      video:
        incomingState.video !== undefined
          ? Boolean(incomingState.video)
          : Boolean(prevState.video),
      screen:
        incomingState.screen !== undefined
          ? Boolean(incomingState.screen)
          : Boolean(prevState.screen),
      handRaised:
        incomingState.handRaised !== undefined
          ? Boolean(incomingState.handRaised)
          : Boolean(prevState.handRaised),
    },
    in_call:
      raw.in_call !== undefined ? Boolean(raw.in_call) : Boolean(existing?.in_call),
    joined_at: raw.joined_at || existing?.joined_at || new Date().toISOString(),
    stream: existing?.stream || null,
    connectionState: existing?.connectionState || 'new',
    quality: existing?.quality ?? 100,
  }
}

export const useWebRTCStore = defineStore('webrtc', () => {
  const globalStore = useGlobalStore()

  // ---- Voice / Call Reactive State ----
  const localStream = ref(null)
  const screenStream = ref(null)

  const isVideoEnabled = ref(false)
  const isAudioEnabled = ref(false)
  const isScreenSharing = ref(false)
  const isHandRaised = ref(false)
  const isInMediaCall = ref(false)

  const websocket = ref(null)
  const wsStatus = ref('disconnected') // 'disconnected' | 'connecting' | 'connected' | 'reconnecting'
  const localParticipantId = ref(getOrCreateParticipantId())

  const activeVoiceRoomId = ref(null)
  const activeVoiceRoomMeta = ref(null)
  const participants = ref([]) // Remote participants in active voice/call room

  // ---- Active Text Chat Reactive State (decoupled from voice!) ----
  const activeChatRoomId = ref(null)
  const activeChatRoomMeta = ref(null)
  const chatParticipants = ref([])
  const chatWsStatus = ref('disconnected') // 'disconnected' | 'connecting' | 'connected' | 'reconnecting'
  const messages = ref([])
  const pinnedMessages = ref([])
  const typingUsers = ref([])
  const unreadChatCount = ref(0)
  const unreadByRoom = ref({})
  const isChatOpen = ref(false)
  const floatingReactions = ref([])

  // Backwards-compatible roomMeta pointing to active voice room or active chat room
  const roomMeta = computed(() => activeVoiceRoomMeta.value || activeChatRoomMeta.value)

  // ---- Media Devices ----
  const selectedAudioInput = ref('')
  const selectedVideoInput = ref('')
  const selectedAudioOutput = ref('')
  const availableDevices = ref({
    audioInputs: [],
    videoInputs: [],
    audioOutputs: [],
  })

  // ---- Stats & Discord Audio Features ----
  const connectionStats = ref({
    rtt: 0,
    bitrate: 0,
    fps: 0,
    peersCount: 0,
  })

  const participantVolumes = ref(loadStoredVolumes())
  const speakingPeers = ref({}) // { [peerId]: boolean }
  const isLocalSpeaking = ref(false)

  const isPushToTalk = ref(loadStoredBool(PTT_ENABLED_KEY, false))
  const pttKey = ref(loadStoredString(PTT_KEY_STORAGE_KEY, 'Space'))
  const isPttActive = ref(false)

  // ---- Non-reactive Internal State ----
  /** @type {Map<string, any>} */
  const peerContexts = new Map()
  const typingTimers = new Map()

  // Voice socket lifecycle
  let voiceIntentionalClose = false
  let voiceReconnectAttempts = 0
  let voiceReconnectTimer = null
  let voicePingTimer = null

  // Separate chat socket lifecycle (used when activeChatRoomId !== activeVoiceRoomId)
  let chatSocket = null
  let chatIntentionalClose = false
  let chatReconnectAttempts = 0
  let chatReconnectTimer = null
  let chatPingTimer = null

  // Cached messages for the voice room when user switches to view another text chat
  let voiceRoomMessagesCache = []
  let voiceRoomPinnedCache = []

  let statsTimer = null
  let lastTypingSentAt = 0
  let deviceChangeListener = null

  // Active Speaker (AudioContext + AnalyserNode) internals
  let vadAudioCtx = null
  let vadPollTimer = null
  /** @type {Map<string, { source: MediaStreamAudioSourceNode, analyser: AnalyserNode, data: Uint8Array, holdUntil: number, streamId: string }>} */
  const vadAnalyzers = new Map()

  // ---- Computed ----
  const hasLocalVideo = computed(() => {
    if (isScreenSharing.value && screenStream.value) {
      return screenStream.value.getVideoTracks().some((t) => t.readyState === 'live')
    }
    if (!isVideoEnabled.value || !localStream.value) return false
    return localStream.value.getVideoTracks().some((t) => t.readyState === 'live' && t.enabled)
  })

  const hasRemoteParticipants = computed(() => participants.value.length > 0)

  const activeCallParticipants = computed(() =>
    participants.value.filter((p) => p.in_call),
  )

  const totalParticipantCount = computed(() => participants.value.length + 1)

  const isConnected = computed(
    () => wsStatus.value === 'connected' || chatWsStatus.value === 'connected',
  )

  const connectionState = computed(() => {
    if (wsStatus.value !== 'connected') {
      return wsStatus.value
    }
    if (!isInMediaCall.value || activeCallParticipants.value.length === 0) {
      return 'connected'
    }
    const states = activeCallParticipants.value.map((p) => p.connectionState)
    if (states.some((s) => s === 'connected')) return 'connected'
    if (states.some((s) => s === 'connecting' || s === 'new')) return 'connecting'
    if (states.every((s) => s === 'failed')) return 'failed'
    return 'connected'
  })

  // ---- Active Speaker Detector (VAD) ----
  const ensureVadContext = () => {
    if (typeof window === 'undefined') return null
    const Ctx = window.AudioContext || window.webkitAudioContext
    if (!Ctx) return null
    try {
      if (!vadAudioCtx) {
        vadAudioCtx = new Ctx()
      }
      if (vadAudioCtx.state === 'suspended') {
        vadAudioCtx.resume().catch(() => {})
      }
      return vadAudioCtx
    } catch {
      return null
    }
  }

  const removeVadStream = (key) => {
    const entry = vadAnalyzers.get(key)
    if (entry) {
      try {
        entry.source.disconnect()
        entry.analyser.disconnect()
      } catch {
        // ignore
      }
      vadAnalyzers.delete(key)
    }
    if (key === '__local__') {
      isLocalSpeaking.value = false
    } else if (speakingPeers.value[key]) {
      const next = { ...speakingPeers.value }
      delete next[key]
      speakingPeers.value = next
    }
  }

  const startVadLoop = () => {
    if (vadPollTimer) return
    vadPollTimer = setInterval(() => {
      if (vadAnalyzers.size === 0) {
        stopVadLoop()
        return
      }
      const now = Date.now()
      let peersChanged = false
      const nextPeers = { ...speakingPeers.value }

      for (const [key, entry] of vadAnalyzers.entries()) {
        if (key === '__local__' && !isAudioEnabled.value) {
          if (isLocalSpeaking.value) isLocalSpeaking.value = false
          continue
        }

        entry.analyser.getByteTimeDomainData(entry.data)
        let sumSq = 0
        for (let i = 0; i < entry.data.length; i++) {
          const normalized = (entry.data[i] - 128) / 128
          sumSq += normalized * normalized
        }
        const rms = Math.sqrt(sumSq / entry.data.length)
        const isLoud = rms > 0.024

        if (isLoud) {
          entry.holdUntil = now + 360
        }
        const speaking = isLoud || now < entry.holdUntil

        if (key === '__local__') {
          if (isLocalSpeaking.value !== speaking) {
            isLocalSpeaking.value = speaking
          }
        } else {
          const prev = Boolean(nextPeers[key])
          if (prev !== speaking) {
            if (speaking) {
              nextPeers[key] = true
            } else {
              delete nextPeers[key]
            }
            peersChanged = true
          }
        }
      }

      if (peersChanged) {
        speakingPeers.value = nextPeers
      }
    }, 100)
  }

  const stopVadLoop = () => {
    if (vadPollTimer) {
      clearInterval(vadPollTimer)
      vadPollTimer = null
    }
  }

  const attachVadStream = (key, stream) => {
    if (!stream || stream.getAudioTracks().length === 0) {
      removeVadStream(key)
      return
    }
    const existing = vadAnalyzers.get(key)
    if (existing && existing.streamId === stream.id) {
      return
    }
    removeVadStream(key)

    const ctx = ensureVadContext()
    if (!ctx) return

    try {
      const source = ctx.createMediaStreamSource(stream)
      const analyser = ctx.createAnalyser()
      analyser.fftSize = 256
      analyser.smoothingTimeConstant = 0.65
      source.connect(analyser)
      vadAnalyzers.set(key, {
        source,
        analyser,
        data: new Uint8Array(analyser.fftSize),
        holdUntil: 0,
        streamId: stream.id,
      })
      startVadLoop()
    } catch {
      // Ignore audio analyser failures on restricted streams
    }
  }

  const clearAllVad = () => {
    for (const key of Array.from(vadAnalyzers.keys())) {
      removeVadStream(key)
    }
    stopVadLoop()
    isLocalSpeaking.value = false
    speakingPeers.value = {}
  }

  // ---- Participant Volumes ----
  const getParticipantVolume = (peerId) => {
    const val = participantVolumes.value[peerId]
    return typeof val === 'number' ? val : 100
  }

  const setParticipantVolume = (peerId, volume) => {
    if (!peerId) return
    const clamped = Math.max(0, Math.min(200, Math.round(Number(volume) || 0)))
    participantVolumes.value = {
      ...participantVolumes.value,
      [peerId]: clamped,
    }
    try {
      localStorage.setItem(VOLUMES_STORAGE_KEY, JSON.stringify(participantVolumes.value))
    } catch {
      // ignore
    }
  }

  // ---- Push-to-Talk (PTT) ----
  const setPushToTalk = (enabled) => {
    isPushToTalk.value = Boolean(enabled)
    try {
      localStorage.setItem(PTT_ENABLED_KEY, String(isPushToTalk.value))
    } catch {
      // ignore
    }

    if (isPushToTalk.value && isInMediaCall.value) {
      // Mute mic by default until PTT key is held
      isPttActive.value = false
      const track = localStream.value?.getAudioTracks()[0]
      if (track) {
        track.enabled = false
      }
      isAudioEnabled.value = false
      broadcastMediaState()
    } else if (!isPushToTalk.value) {
      isPttActive.value = false
    }
  }

  const setPttKey = (keyCode) => {
    if (!keyCode) return
    pttKey.value = String(keyCode)
    try {
      localStorage.setItem(PTT_KEY_STORAGE_KEY, pttKey.value)
    } catch {
      // ignore
    }
  }

  const setPttActive = (active) => {
    if (!isPushToTalk.value || !isInMediaCall.value) return
    const next = Boolean(active)
    if (next === isPttActive.value) return

    isPttActive.value = next
    const track = localStream.value?.getAudioTracks()[0]
    if (track && track.readyState === 'live') {
      track.enabled = next
      isAudioEnabled.value = next
      playPttSound(next)
      broadcastMediaState()
    } else if (next) {
      // Try requesting mic if user didn't have an audio track yet
      toggleAudio()
    }
  }

  // ---- Helpers ----
  const getRtcConfig = () => {
    const serverIce = globalStore.config?.ice_servers
    const iceServers =
      Array.isArray(serverIce) && serverIce.length > 0 ? serverIce : DEFAULT_STUN_SERVERS
    return {
      iceServers,
      iceCandidatePoolSize: 10,
    }
  }

  const sendVoiceWS = (payload) => {
    if (websocket.value && websocket.value.readyState === WebSocket.OPEN) {
      websocket.value.send(JSON.stringify(payload))
      return true
    }
    return false
  }

  const isViewingVoiceRoom = () =>
    Boolean(activeVoiceRoomId.value && activeVoiceRoomId.value === activeChatRoomId.value)

  const sendChatWS = (payload) => {
    if (chatSocket && chatSocket.readyState === WebSocket.OPEN) {
      chatSocket.send(JSON.stringify(payload))
      return true
    }
    if (isViewingVoiceRoom() || !activeChatRoomId.value) {
      return sendVoiceWS(payload)
    }
    return false
  }

  const getCurrentMediaState = () => ({
    audio: Boolean(isAudioEnabled.value),
    video: Boolean(isVideoEnabled.value),
    screen: Boolean(isScreenSharing.value),
    handRaised: Boolean(isHandRaised.value),
  })

  const broadcastMediaState = () => {
    sendVoiceWS({
      type: 'media_state',
      state: getCurrentMediaState(),
      in_call: Boolean(isInMediaCall.value),
    })
  }

  const findParticipant = (peerId) => participants.value.find((p) => p.id === peerId)

  const upsertParticipant = (listRef, raw) => {
    const id = raw.participant_id || raw.id
    if (!id || id === localParticipantId.value) return null

    const index = listRef.value.findIndex((p) => p.id === id)
    if (index === -1) {
      const normalized = normalizeParticipant(raw)
      listRef.value.push(normalized)
      return normalized
    }
    const updated = normalizeParticipant(raw, listRef.value[index])
    listRef.value[index] = updated
    return updated
  }

  // ---- Device Enumeration & Local Media ----
  const enumerateDevices = async () => {
    const devices = await mediaService.getMediaDevices()
    availableDevices.value = {
      audioInputs: devices.audioDevices,
      videoInputs: devices.videoDevices,
      audioOutputs: devices.audioOutputDevices,
    }

    if (
      devices.audioDevices.length > 0 &&
      !devices.audioDevices.some((d) => d.deviceId === selectedAudioInput.value)
    ) {
      selectedAudioInput.value = devices.audioDevices[0].deviceId
    }
    if (
      devices.videoDevices.length > 0 &&
      !devices.videoDevices.some((d) => d.deviceId === selectedVideoInput.value)
    ) {
      selectedVideoInput.value = devices.videoDevices[0].deviceId
    }
    if (
      devices.audioOutputDevices.length > 0 &&
      !devices.audioOutputDevices.some((d) => d.deviceId === selectedAudioOutput.value)
    ) {
      selectedAudioOutput.value = devices.audioOutputDevices[0].deviceId
    }

    return availableDevices.value
  }

  const attachDeviceChangeListener = () => {
    if (!deviceChangeListener && navigator.mediaDevices?.addEventListener) {
      deviceChangeListener = () => {
        enumerateDevices()
      }
      navigator.mediaDevices.addEventListener('devicechange', deviceChangeListener)
    }
  }

  const detachDeviceChangeListener = () => {
    if (deviceChangeListener && navigator.mediaDevices?.removeEventListener) {
      navigator.mediaDevices.removeEventListener('devicechange', deviceChangeListener)
      deviceChangeListener = null
    }
  }

  const buildVideoConstraint = (deviceId) => {
    const constraint = {
      width: { ideal: 1280, max: 1920 },
      height: { ideal: 720, max: 1080 },
      frameRate: { ideal: 30, max: 60 },
    }
    if (deviceId) constraint.deviceId = { ideal: deviceId }
    return constraint
  }

  const buildAudioConstraint = (deviceId) => {
    const constraint = {
      echoCancellation: true,
      noiseSuppression: true,
      autoGainControl: true,
    }
    if (deviceId) constraint.deviceId = { ideal: deviceId }
    return constraint
  }

  const stopLocalMedia = () => {
    removeVadStream('__local__')
    if (localStream.value) {
      localStream.value.getTracks().forEach((track) => track.stop())
      localStream.value = null
    }
    if (screenStream.value) {
      screenStream.value.getTracks().forEach((track) => track.stop())
      screenStream.value = null
    }
    isVideoEnabled.value = false
    isAudioEnabled.value = false
    isScreenSharing.value = false
    isPttActive.value = false
  }

  const initializeLocalMedia = async ({
    video = true,
    audio = true,
    videoDeviceId,
    audioDeviceId,
  } = {}) => {
    if (!navigator.mediaDevices?.getUserMedia) {
      return {
        success: false,
        error: 'Браузер не поддерживает доступ к камере и микрофону (требуется HTTPS или localhost)',
      }
    }

    if (!video && !audio) {
      stopLocalMedia()
      return { success: true, stream: null }
    }

    const vId = videoDeviceId || selectedVideoInput.value || undefined
    const aId = audioDeviceId || selectedAudioInput.value || undefined

    const attempts = []
    if (video && audio) {
      attempts.push({ video: buildVideoConstraint(vId), audio: buildAudioConstraint(aId) })
      attempts.push({ video: true, audio: true })
      attempts.push({ video: false, audio: buildAudioConstraint(aId) })
      attempts.push({ video: buildVideoConstraint(vId), audio: false })
    } else if (video) {
      attempts.push({ video: buildVideoConstraint(vId), audio: false })
      attempts.push({ video: true, audio: false })
    } else if (audio) {
      attempts.push({ video: false, audio: buildAudioConstraint(aId) })
      attempts.push({ video: false, audio: true })
    }

    let lastError = null
    for (const constraints of attempts) {
      try {
        const stream = await navigator.mediaDevices.getUserMedia(constraints)
        if (localStream.value) {
          localStream.value.getTracks().forEach((t) => t.stop())
        }
        localStream.value = markRaw(stream)

        const videoTrack = stream.getVideoTracks()[0]
        const audioTrack = stream.getAudioTracks()[0]

        // Respect Push-to-Talk mode on initial media acquisition
        if (audioTrack && isPushToTalk.value) {
          audioTrack.enabled = false
        }

        isVideoEnabled.value = Boolean(videoTrack && videoTrack.enabled)
        isAudioEnabled.value = Boolean(audioTrack && audioTrack.enabled)

        if (videoTrack?.getSettings?.().deviceId) {
          selectedVideoInput.value = videoTrack.getSettings().deviceId
        }
        if (audioTrack?.getSettings?.().deviceId) {
          selectedAudioInput.value = audioTrack.getSettings().deviceId
        }

        attachVadStream('__local__', stream)
        await enumerateDevices()
        return { success: true, stream }
      } catch (error) {
        lastError = error
        if (error?.name === 'NotAllowedError' || error?.name === 'PermissionDeniedError') {
          break
        }
      }
    }

    return {
      success: false,
      error: mediaService.getMediaErrorMessage(lastError),
    }
  }

  // ---- Multi-party WebRTC Mesh (Perfect Negotiation) ----
  const closePeerConnection = (peerId) => {
    removeVadStream(peerId)
    const ctx = peerContexts.get(peerId)
    if (!ctx) return

    if (ctx.iceRestartTimer) {
      clearTimeout(ctx.iceRestartTimer)
    }

    try {
      ctx.pc.onicecandidate = null
      ctx.pc.ontrack = null
      ctx.pc.onnegotiationneeded = null
      ctx.pc.onconnectionstatechange = null
      ctx.pc.oniceconnectionstatechange = null
      ctx.pc.close()
    } catch {
      // ignore
    }

    peerContexts.delete(peerId)

    const participant = findParticipant(peerId)
    if (participant) {
      participant.stream = null
      participant.connectionState = 'new'
      participant.quality = 100
    }
  }

  const closeAllPeerConnections = () => {
    for (const peerId of Array.from(peerContexts.keys())) {
      closePeerConnection(peerId)
    }
    connectionStats.value = { rtt: 0, bitrate: 0, fps: 0, peersCount: 0 }
  }

  const flushPendingCandidates = async (ctx) => {
    if (!ctx.pendingCandidates.length || !ctx.pc.remoteDescription) return
    const queued = ctx.pendingCandidates.splice(0, ctx.pendingCandidates.length)
    for (const candidate of queued) {
      try {
        await ctx.pc.addIceCandidate(new RTCIceCandidate(candidate))
      } catch (err) {
        if (!ctx.ignoreOffer) {
          console.warn('Не удалось применить отложенный ICE-кандидат:', err)
        }
      }
    }
  }

  const getActiveOutgoingVideoTrack = () => {
    if (isScreenSharing.value && screenStream.value) {
      const screenTrack = screenStream.value.getVideoTracks()[0]
      if (screenTrack && screenTrack.readyState === 'live') return screenTrack
    }
    const camTrack = localStream.value?.getVideoTracks()[0]
    return camTrack && camTrack.readyState === 'live' ? camTrack : null
  }

  const getActiveOutgoingAudioTrack = () => {
    const audioTrack = localStream.value?.getAudioTracks()[0]
    return audioTrack && audioTrack.readyState === 'live' ? audioTrack : null
  }

  const getOrCreatePeerContext = (peerId) => {
    if (peerContexts.has(peerId)) {
      return peerContexts.get(peerId)
    }

    const pc = new RTCPeerConnection(getRtcConfig())
    const polite = String(localParticipantId.value) < String(peerId)

    const ctx = {
      peerId,
      pc,
      polite,
      makingOffer: false,
      ignoreOffer: false,
      isSettingRemoteAnswerPending: false,
      pendingCandidates: [],
      iceRestartTimer: null,
      prevBytes: 0,
      prevTimestamp: 0,
    }

    peerContexts.set(peerId, ctx)

    const audioTrack = getActiveOutgoingAudioTrack()
    const videoTrack = getActiveOutgoingVideoTrack()

    if (audioTrack) {
      pc.addTrack(audioTrack, localStream.value)
    } else {
      pc.addTransceiver('audio', { direction: 'recvonly' })
    }

    if (videoTrack) {
      const sourceStream =
        isScreenSharing.value && screenStream.value ? screenStream.value : localStream.value
      pc.addTrack(videoTrack, sourceStream)
    } else {
      pc.addTransceiver('video', { direction: 'recvonly' })
    }

    pc.ontrack = (event) => {
      const participant = findParticipant(peerId)
      if (!participant) return

      let targetStream = event.streams && event.streams[0]
      if (!targetStream) {
        targetStream = participant.stream
          ? new MediaStream([...participant.stream.getTracks(), event.track])
          : new MediaStream([event.track])
      } else {
        targetStream = new MediaStream(targetStream.getTracks())
      }

      participant.stream = markRaw(targetStream)
      if (targetStream.getAudioTracks().length > 0) {
        attachVadStream(peerId, targetStream)
      }

      event.track.onended = () => {
        const p = findParticipant(peerId)
        if (!p || !p.stream) return
        const remaining = p.stream.getTracks().filter((t) => t.readyState === 'live')
        p.stream = remaining.length > 0 ? markRaw(new MediaStream(remaining)) : null
        if (!p.stream || p.stream.getAudioTracks().length === 0) {
          removeVadStream(peerId)
        }
      }
    }

    pc.onicecandidate = (event) => {
      if (event.candidate) {
        sendVoiceWS({
          type: 'ice_candidate',
          target: peerId,
          candidate: event.candidate,
        })
      }
    }

    pc.onnegotiationneeded = async () => {
      if (ctx.makingOffer || pc.signalingState === 'closed') return
      try {
        ctx.makingOffer = true
        const offer = await pc.createOffer()
        if (pc.signalingState !== 'stable') return
        await pc.setLocalDescription(offer)
        sendVoiceWS({
          type: 'offer',
          target: peerId,
          offer: pc.localDescription,
        })
      } catch (error) {
        console.warn(`Ошибка negotiationneeded для ${peerId}:`, error)
      } finally {
        ctx.makingOffer = false
      }
    }

    const updatePeerState = () => {
      const participant = findParticipant(peerId)
      const state = pc.connectionState || pc.iceConnectionState || 'new'
      if (participant) {
        participant.connectionState = state
      }

      if (state === 'failed' || pc.iceConnectionState === 'failed') {
        if (!ctx.iceRestartTimer && pc.signalingState !== 'closed') {
          ctx.iceRestartTimer = setTimeout(async () => {
            ctx.iceRestartTimer = null
            if (!peerContexts.has(peerId) || pc.signalingState === 'closed') return
            try {
              ctx.makingOffer = true
              const offer = await pc.createOffer({ iceRestart: true })
              await pc.setLocalDescription(offer)
              sendVoiceWS({
                type: 'offer',
                target: peerId,
                offer: pc.localDescription,
              })
            } catch (err) {
              console.warn(`ICE restart для ${peerId} не удался:`, err)
            } finally {
              ctx.makingOffer = false
            }
          }, 1200)
        }
      }
    }

    pc.onconnectionstatechange = updatePeerState
    pc.oniceconnectionstatechange = updatePeerState

    return ctx
  }

  const syncAllPeerConnections = () => {
    if (!isInMediaCall.value) {
      closeAllPeerConnections()
      return
    }

    const activeIds = new Set()
    for (const p of participants.value) {
      if (p.in_call && p.id !== localParticipantId.value) {
        activeIds.add(p.id)
        if (!peerContexts.has(p.id)) {
          getOrCreatePeerContext(p.id)
        }
      }
    }

    for (const existingPeerId of Array.from(peerContexts.keys())) {
      if (!activeIds.has(existingPeerId)) {
        closePeerConnection(existingPeerId)
      }
    }
  }

  const handleWebRTCOffer = async (data) => {
    const senderId = data.sender
    if (!senderId || !data.offer || !isInMediaCall.value) return

    const existing = findParticipant(senderId)
    if (existing && !existing.in_call) {
      existing.in_call = true
    }

    const ctx = getOrCreatePeerContext(senderId)
    const { pc } = ctx

    try {
      const readyForOffer =
        !ctx.makingOffer &&
        (pc.signalingState === 'stable' || ctx.isSettingRemoteAnswerPending)
      const offerCollision = !readyForOffer

      ctx.ignoreOffer = !ctx.polite && offerCollision
      if (ctx.ignoreOffer) return

      if (offerCollision && pc.signalingState !== 'stable') {
        await pc.setLocalDescription({ type: 'rollback' })
      }

      await pc.setRemoteDescription(new RTCSessionDescription(data.offer))
      await flushPendingCandidates(ctx)

      const answer = await pc.createAnswer()
      await pc.setLocalDescription(answer)

      sendVoiceWS({
        type: 'answer',
        target: senderId,
        answer: pc.localDescription,
      })
    } catch (error) {
      console.error(`Ошибка обработки WebRTC offer от ${senderId}:`, error)
    }
  }

  const handleWebRTCAnswer = async (data) => {
    const senderId = data.sender
    if (!senderId || !data.answer) return

    const ctx = peerContexts.get(senderId)
    if (!ctx || ctx.pc.signalingState !== 'have-local-offer') return

    try {
      ctx.isSettingRemoteAnswerPending = true
      await ctx.pc.setRemoteDescription(new RTCSessionDescription(data.answer))
      ctx.isSettingRemoteAnswerPending = false
      await flushPendingCandidates(ctx)
    } catch (error) {
      ctx.isSettingRemoteAnswerPending = false
      console.error(`Ошибка обработки WebRTC answer от ${senderId}:`, error)
    }
  }

  const handleICECandidate = async (data) => {
    const senderId = data.sender
    if (!senderId || !data.candidate) return

    const ctx = peerContexts.get(senderId)
    if (!ctx) return

    if (!ctx.pc.remoteDescription) {
      ctx.pendingCandidates.push(data.candidate)
      return
    }

    try {
      await ctx.pc.addIceCandidate(new RTCIceCandidate(data.candidate))
    } catch (error) {
      if (!ctx.ignoreOffer) {
        console.warn(`Ошибка добавления ICE-кандидата от ${senderId}:`, error)
      }
    }
  }

  const updateTrackOnAllPeers = async (kind, newTrack, stream) => {
    for (const ctx of peerContexts.values()) {
      const { pc } = ctx
      if (pc.signalingState === 'closed') continue

      const transceivers = pc.getTransceivers ? pc.getTransceivers() : []
      const matchingTransceiver = transceivers.find(
        (t) => t.sender?.track?.kind === kind || t.receiver?.track?.kind === kind,
      )

      if (matchingTransceiver) {
        try {
          if (newTrack && matchingTransceiver.direction === 'recvonly') {
            matchingTransceiver.direction = 'sendrecv'
          }
          await matchingTransceiver.sender.replaceTrack(newTrack || null)
        } catch (err) {
          console.warn(`Не удалось заменить ${kind}-трек для ${ctx.peerId}:`, err)
        }
      } else if (newTrack && stream) {
        try {
          pc.addTrack(newTrack, stream)
        } catch (err) {
          console.warn(`Не удалось добавить ${kind}-трек для ${ctx.peerId}:`, err)
        }
      }
    }
  }

  // ---- Stats Polling ----
  const startStatsPolling = () => {
    stopStatsPolling()
    statsTimer = setInterval(async () => {
      if (!isInMediaCall.value || peerContexts.size === 0) {
        connectionStats.value = { rtt: 0, bitrate: 0, fps: 0, peersCount: 0 }
        return
      }

      let rttSum = 0
      let rttCount = 0
      let totalBitrateKbps = 0
      let maxFps = 0
      let connectedPeers = 0

      for (const [peerId, ctx] of peerContexts.entries()) {
        if (ctx.pc.connectionState === 'connected') connectedPeers += 1
        try {
          const stats = await ctx.pc.getStats()
          let peerRttMs = 0
          let peerBytes = 0
          let peerFps = 0
          let packetsLost = 0
          let packetsReceived = 0

          stats.forEach((report) => {
            if (report.type === 'candidate-pair' && report.state === 'succeeded') {
              if (typeof report.currentRoundTripTime === 'number') {
                peerRttMs = report.currentRoundTripTime * 1000
              }
              peerBytes += (report.bytesSent || 0) + (report.bytesReceived || 0)
            } else if (report.type === 'inbound-rtp' && report.kind === 'video') {
              if (typeof report.framesPerSecond === 'number') {
                peerFps = Math.max(peerFps, report.framesPerSecond)
              }
              packetsLost += report.packetsLost || 0
              packetsReceived += report.packetsReceived || 0
            }
          })

          const now = Date.now()
          if (ctx.prevTimestamp > 0 && peerBytes >= ctx.prevBytes) {
            const dtSec = (now - ctx.prevTimestamp) / 1000
            if (dtSec > 0) {
              totalBitrateKbps += ((peerBytes - ctx.prevBytes) * 8) / (dtSec * 1000)
            }
          }
          ctx.prevBytes = peerBytes
          ctx.prevTimestamp = now

          if (peerRttMs > 0) {
            rttSum += peerRttMs
            rttCount += 1
          }
          maxFps = Math.max(maxFps, peerFps)

          let score = 100
          if (peerRttMs > 120) score -= Math.min(35, (peerRttMs - 120) / 8)
          if (packetsReceived > 0) {
            const lossRate = packetsLost / (packetsReceived + packetsLost)
            score -= Math.min(45, lossRate * 300)
          }
          const participant = findParticipant(peerId)
          if (participant) {
            participant.quality = Math.max(10, Math.min(100, Math.round(score)))
          }
        } catch {
          // ignore
        }
      }

      connectionStats.value = {
        rtt: rttCount > 0 ? Math.round(rttSum / rttCount) : 0,
        bitrate: Math.round(totalBitrateKbps),
        fps: Math.round(maxFps),
        peersCount: connectedPeers,
      }
    }, 3000)
  }

  const stopStatsPolling = () => {
    if (statsTimer) {
      clearInterval(statsTimer)
      statsTimer = null
    }
  }

  // ---- Chat Event Processors (shared by single-room & split-chat modes) ----
  const applyChatMessageEvent = (msg, roomId) => {
    if (!msg) return
    const isActiveChat = !activeChatRoomId.value || activeChatRoomId.value === roomId

    // Always keep voice room cache up to date if this belongs to the voice room
    if (roomId && roomId === activeVoiceRoomId.value) {
      if (!voiceRoomMessagesCache.some((m) => String(m.id) === String(msg.id))) {
        voiceRoomMessagesCache.push(msg)
      }
    }

    if (isActiveChat) {
      if (!messages.value.some((m) => String(m.id) === String(msg.id))) {
        messages.value.push(msg)
      }
      if (msg.sender_id) {
        typingUsers.value = typingUsers.value.filter((u) => u.participant_id !== msg.sender_id)
      }
    }

    const isOwn = msg.sender_id === localParticipantId.value
    if (!isOwn && !msg.is_system) {
      playMessageSound()
      if (!isActiveChat || !isChatOpen.value) {
        if (isActiveChat && !isChatOpen.value) {
          unreadChatCount.value += 1
        }
        if (roomId) {
          unreadByRoom.value = {
            ...unreadByRoom.value,
            [roomId]: (unreadByRoom.value[roomId] || 0) + 1,
          }
        }
      }
    }
  }

  const applyReactionUpdateEvent = (data, roomId) => {
    const updateInList = (list) => {
      const msg = list.find((m) => String(m.id) === String(data.message_id))
      if (msg) msg.reactions = data.reactions || {}
    }
    if (roomId && roomId === activeVoiceRoomId.value) {
      updateInList(voiceRoomMessagesCache)
    }
    if (!activeChatRoomId.value || activeChatRoomId.value === roomId) {
      updateInList(messages.value)
      updateInList(pinnedMessages.value)
    }
  }

  const applyMessagePinnedEvent = (data, roomId) => {
    const messageId = data.message_id
    const isPinned = Boolean(data.is_pinned)
    const pinnedBy = data.pinned_by || ''

    const syncLists = (msgList, pinnedList) => {
      const target = msgList.find((m) => String(m.id) === String(messageId))
      if (target) {
        target.is_pinned = isPinned
        target.pinned_by = isPinned ? pinnedBy : ''
      }
      if (isPinned) {
        const existingIdx = pinnedList.findIndex((m) => String(m.id) === String(messageId))
        if (existingIdx === -1 && target) {
          pinnedList.push(target)
        } else if (existingIdx !== -1) {
          pinnedList[existingIdx].is_pinned = true
          pinnedList[existingIdx].pinned_by = pinnedBy
        }
      } else {
        const idx = pinnedList.findIndex((m) => String(m.id) === String(messageId))
        if (idx !== -1) pinnedList.splice(idx, 1)
      }
    }

    if (roomId && roomId === activeVoiceRoomId.value) {
      syncLists(voiceRoomMessagesCache, voiceRoomPinnedCache)
    }
    if (!activeChatRoomId.value || activeChatRoomId.value === roomId) {
      syncLists(messages.value, pinnedMessages.value)
    }
  }

  const applyTypingEvent = (data, roomId) => {
    if (activeChatRoomId.value && activeChatRoomId.value !== roomId) return
    const pid = data.participant_id
    if (!pid || pid === localParticipantId.value) return

    if (typingTimers.has(pid)) {
      clearTimeout(typingTimers.get(pid))
      typingTimers.delete(pid)
    }

    if (data.is_typing) {
      if (!typingUsers.value.some((u) => u.participant_id === pid)) {
        typingUsers.value.push({
          participant_id: pid,
          display_name: data.display_name || 'Участник',
        })
      }
      const timer = setTimeout(() => {
        typingUsers.value = typingUsers.value.filter((u) => u.participant_id !== pid)
        typingTimers.delete(pid)
      }, 5000)
      typingTimers.set(pid, timer)
    } else {
      typingUsers.value = typingUsers.value.filter((u) => u.participant_id !== pid)
    }
  }

  // ---- Voice WebSocket Message Handling ----
  const handleVoiceWSMessage = async (data, roomId) => {
    switch (data.type) {
      case 'room_state': {
        if (data.self_id) {
          localParticipantId.value = data.self_id
          try {
            sessionStorage.setItem(PARTICIPANT_ID_KEY, data.self_id)
          } catch {
            // ignore
          }
        }
        if (data.room) {
          activeVoiceRoomMeta.value = data.room
          if (isViewingVoiceRoom()) {
            activeChatRoomMeta.value = data.room
          }
        }

        const existingMap = new Map(participants.value.map((p) => [p.id, p]))
        const incomingList = Array.isArray(data.participants) ? data.participants : []
        const nextParticipants = []

        for (const raw of incomingList) {
          const id = raw.participant_id || raw.id
          if (!id || id === localParticipantId.value) continue
          nextParticipants.push(normalizeParticipant(raw, existingMap.get(id) || null))
        }
        participants.value = nextParticipants

        const incomingMessages = Array.isArray(data.messages) ? data.messages : []
        const incomingPinned = Array.isArray(data.pinned_messages)
          ? data.pinned_messages
          : incomingMessages.filter((m) => m.is_pinned)

        voiceRoomMessagesCache = [...incomingMessages]
        voiceRoomPinnedCache = [...incomingPinned]

        if (isViewingVoiceRoom()) {
          chatParticipants.value = nextParticipants
          messages.value = [...incomingMessages]
          pinnedMessages.value = [...incomingPinned]
          chatWsStatus.value = 'connected'
        }

        broadcastMediaState()
        syncAllPeerConnections()
        break
      }

      case 'user_joined': {
        const raw = data.participant || data
        const id = raw.participant_id || data.participant_id
        if (!id || id === localParticipantId.value) return

        const existed = Boolean(findParticipant(id))
        const participant = upsertParticipant(participants, { ...raw, participant_id: id })
        if (isViewingVoiceRoom()) {
          chatParticipants.value = participants.value
        }

        if (!existed && participant) {
          if (isInMediaCall.value && participant.in_call) {
            playJoinSound()
          }
          globalStore.addNotification(`${participant.display_name} присоединился`, 'info', 2500)
        }

        if (isInMediaCall.value && participant?.in_call) {
          getOrCreatePeerContext(id)
        }
        break
      }

      case 'user_left': {
        const peerId = data.participant_id
        if (!peerId) return

        const existing = findParticipant(peerId)
        const wasInCall = Boolean(existing?.in_call)
        closePeerConnection(peerId)
        participants.value = participants.value.filter((p) => p.id !== peerId)
        if (isViewingVoiceRoom()) {
          chatParticipants.value = participants.value
          typingUsers.value = typingUsers.value.filter((u) => u.participant_id !== peerId)
        }

        if (isInMediaCall.value && wasInCall) {
          playLeaveSound()
        }
        const name = data.display_name || existing?.display_name
        if (name) {
          globalStore.addNotification(`${name} вышел из комнаты`, 'info', 2500)
        }
        break
      }

      case 'webrtc_offer':
        await handleWebRTCOffer(data)
        break

      case 'webrtc_answer':
        await handleWebRTCAnswer(data)
        break

      case 'ice_candidate':
        await handleICECandidate(data)
        break

      case 'media_state_update': {
        const peerId = data.participant_id
        if (!peerId || peerId === localParticipantId.value) return

        const participant = findParticipant(peerId)
        if (participant) {
          const prevInCall = participant.in_call
          if (data.state && typeof data.state === 'object') {
            participant.media_state = { ...participant.media_state, ...data.state }
          }
          if (typeof data.in_call === 'boolean') {
            participant.in_call = data.in_call
          }

          if (participant.in_call && isInMediaCall.value) {
            if (!prevInCall) playJoinSound()
            if (!peerContexts.has(peerId)) {
              getOrCreatePeerContext(peerId)
            }
          } else if (!participant.in_call) {
            if (prevInCall && isInMediaCall.value) playLeaveSound()
            closePeerConnection(peerId)
          }
        }
        break
      }

      case 'chat_message':
        applyChatMessageEvent(data.message, roomId)
        break

      case 'chat_reaction_update':
        applyReactionUpdateEvent(data, roomId)
        break

      case 'message_pinned':
        applyMessagePinnedEvent(data, roomId)
        break

      case 'typing':
        applyTypingEvent(data, roomId)
        break

      case 'call_reaction': {
        if (!data.emoji) return
        const reactionId = `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`
        const left = Math.round(12 + Math.random() * 76)
        floatingReactions.value.push({
          id: reactionId,
          emoji: data.emoji,
          display_name: data.display_name || 'Участник',
          left,
        })
        setTimeout(() => {
          floatingReactions.value = floatingReactions.value.filter((r) => r.id !== reactionId)
        }, 3000)
        break
      }

      case 'participant_updated': {
        const peerId = data.participant_id
        if (!peerId || peerId === localParticipantId.value) return
        const participant = findParticipant(peerId)
        if (participant) {
          if (data.display_name) participant.display_name = data.display_name
          if (data.avatar_color) participant.avatar_color = data.avatar_color
        }
        break
      }

      case 'pong':
        break

      case 'error':
        globalStore.addNotification(data.message || data.error || 'Ошибка комнаты', 'error', 5000)
        break
    }
  }

  // ---- Separate Chat WebSocket Message Handling (Split Mode) ----
  const handleChatWSMessage = (data, roomId) => {
    if (activeChatRoomId.value !== roomId) return

    switch (data.type) {
      case 'room_state': {
        if (data.self_id && !localParticipantId.value) {
          localParticipantId.value = data.self_id
        }
        if (data.room) {
          activeChatRoomMeta.value = data.room
        }
        const incomingList = Array.isArray(data.participants) ? data.participants : []
        chatParticipants.value = incomingList
          .filter((raw) => (raw.participant_id || raw.id) !== localParticipantId.value)
          .map((raw) => normalizeParticipant(raw))

        const incomingMessages = Array.isArray(data.messages) ? data.messages : []
        messages.value = incomingMessages
        pinnedMessages.value = Array.isArray(data.pinned_messages)
          ? data.pinned_messages
          : incomingMessages.filter((m) => m.is_pinned)
        break
      }

      case 'user_joined': {
        const raw = data.participant || data
        const id = raw.participant_id || data.participant_id
        if (!id || id === localParticipantId.value) return
        upsertParticipant(chatParticipants, { ...raw, participant_id: id })
        break
      }

      case 'user_left': {
        const peerId = data.participant_id
        if (!peerId) return
        chatParticipants.value = chatParticipants.value.filter((p) => p.id !== peerId)
        typingUsers.value = typingUsers.value.filter((u) => u.participant_id !== peerId)
        break
      }

      case 'media_state_update': {
        const peerId = data.participant_id
        const participant = chatParticipants.value.find((p) => p.id === peerId)
        if (participant) {
          if (data.state) participant.media_state = { ...participant.media_state, ...data.state }
          if (typeof data.in_call === 'boolean') participant.in_call = data.in_call
        }
        break
      }

      case 'chat_message':
        applyChatMessageEvent(data.message, roomId)
        break

      case 'chat_reaction_update':
        applyReactionUpdateEvent(data, roomId)
        break

      case 'message_pinned':
        applyMessagePinnedEvent(data, roomId)
        break

      case 'typing':
        applyTypingEvent(data, roomId)
        break

      case 'participant_updated': {
        const peerId = data.participant_id
        const participant = chatParticipants.value.find((p) => p.id === peerId)
        if (participant) {
          if (data.display_name) participant.display_name = data.display_name
          if (data.avatar_color) participant.avatar_color = data.avatar_color
        }
        break
      }

      case 'pong':
        break

      case 'error':
        globalStore.addNotification(data.message || data.error || 'Ошибка чата', 'error', 5000)
        break
    }
  }

  // ---- WebSocket Builders ----
  const buildRoomWsUrl = (roomId, inCallFlag) => {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    const wsHost = import.meta.env.VITE_WS_HOST || window.location.host
    const params = new URLSearchParams({
      name: globalStore.displayName || 'Участник',
      pid: localParticipantId.value,
      color: globalStore.avatarColor || '#7c3aed',
      in_call: inCallFlag ? 'true' : 'false',
    })
    return `${protocol}//${wsHost}/ws/room/${roomId}/?${params.toString()}`
  }

  const stopVoicePing = () => {
    if (voicePingTimer) {
      clearInterval(voicePingTimer)
      voicePingTimer = null
    }
  }

  const stopChatPing = () => {
    if (chatPingTimer) {
      clearInterval(chatPingTimer)
      chatPingTimer = null
    }
  }

  const closeChatSocketOnly = () => {
    chatIntentionalClose = true
    stopChatPing()
    if (chatReconnectTimer) {
      clearTimeout(chatReconnectTimer)
      chatReconnectTimer = null
    }
    if (chatSocket) {
      try {
        chatSocket.onopen = null
        chatSocket.onmessage = null
        chatSocket.onerror = null
        chatSocket.onclose = null
        chatSocket.close(1000, 'Chat switched')
      } catch {
        // ignore
      }
      chatSocket = null
    }
  }

  const openVoiceWebSocket = (roomId) => {
    return new Promise((resolve, reject) => {
      if (websocket.value) {
        try {
          websocket.value.onopen = null
          websocket.value.onmessage = null
          websocket.value.onclose = null
          websocket.value.onerror = null
          websocket.value.close(1000, 'Reconnecting')
        } catch {
          // ignore
        }
        websocket.value = null
      }

      wsStatus.value = voiceReconnectAttempts > 0 ? 'reconnecting' : 'connecting'
      if (isViewingVoiceRoom()) {
        chatWsStatus.value = wsStatus.value
      }

      const ws = new WebSocket(buildRoomWsUrl(roomId, isInMediaCall.value))
      websocket.value = markRaw(ws)

      let settled = false
      const connectTimeout = setTimeout(() => {
        if (!settled) {
          settled = true
          try {
            ws.close()
          } catch {
            // ignore
          }
          reject(new Error('Превышено время ожидания подключения к комнате'))
        }
      }, 10000)

      ws.onopen = () => {
        clearTimeout(connectTimeout)
        wsStatus.value = 'connected'
        if (isViewingVoiceRoom()) chatWsStatus.value = 'connected'
        voiceReconnectAttempts = 0
        stopVoicePing()
        voicePingTimer = setInterval(() => sendVoiceWS({ type: 'ping' }), 25000)
        if (!settled) {
          settled = true
          resolve()
        }
      }

      ws.onmessage = async (event) => {
        try {
          const parsed = JSON.parse(event.data)
          await handleVoiceWSMessage(parsed, roomId)
        } catch (error) {
          console.error('Ошибка обработки WS-сообщения:', error)
        }
      }

      ws.onerror = () => {
        if (!settled) {
          clearTimeout(connectTimeout)
          settled = true
          reject(new Error('Не удалось подключиться к серверу комнаты'))
        }
      }

      ws.onclose = (event) => {
        clearTimeout(connectTimeout)
        stopVoicePing()

        if (voiceIntentionalClose || event.code === 1000) {
          wsStatus.value = 'disconnected'
          if (isViewingVoiceRoom()) chatWsStatus.value = 'disconnected'
          return
        }

        if (event.code === 4004 || event.code === 4003 || event.code === 4404 || event.code === 4403) {
          wsStatus.value = 'disconnected'
          if (isViewingVoiceRoom()) chatWsStatus.value = 'disconnected'
          globalStore.addNotification(
            event.reason || 'Комната недоступна или достигнут лимит участников',
            'error',
            6000,
          )
          return
        }

        if (activeVoiceRoomId.value === roomId && voiceReconnectAttempts < 6) {
          voiceReconnectAttempts += 1
          wsStatus.value = 'reconnecting'
          if (isViewingVoiceRoom()) chatWsStatus.value = 'reconnecting'
          const delay = Math.min(15000, 1000 * Math.pow(2, voiceReconnectAttempts - 1))
          voiceReconnectTimer = setTimeout(() => {
            if (!voiceIntentionalClose && activeVoiceRoomId.value === roomId) {
              openVoiceWebSocket(roomId).catch(() => {})
            }
          }, delay)
        } else {
          wsStatus.value = 'disconnected'
          if (isViewingVoiceRoom()) chatWsStatus.value = 'disconnected'
          globalStore.addNotification('Соединение с комнатой прервано', 'error', 5000)
        }
      }
    })
  }

  const openSeparateChatWebSocket = (roomId) => {
    return new Promise((resolve, reject) => {
      closeChatSocketOnly()
      chatIntentionalClose = false
      chatWsStatus.value = chatReconnectAttempts > 0 ? 'reconnecting' : 'connecting'

      const ws = new WebSocket(buildRoomWsUrl(roomId, false))
      chatSocket = markRaw(ws)

      let settled = false
      const connectTimeout = setTimeout(() => {
        if (!settled) {
          settled = true
          try {
            ws.close()
          } catch {
            // ignore
          }
          reject(new Error('Таймаут подключения к чату'))
        }
      }, 10000)

      ws.onopen = () => {
        clearTimeout(connectTimeout)
        chatWsStatus.value = 'connected'
        chatReconnectAttempts = 0
        stopChatPing()
        chatPingTimer = setInterval(() => {
          if (chatSocket && chatSocket.readyState === WebSocket.OPEN) {
            chatSocket.send(JSON.stringify({ type: 'ping' }))
          }
        }, 25000)
        if (!settled) {
          settled = true
          resolve()
        }
      }

      ws.onmessage = (event) => {
        try {
          const parsed = JSON.parse(event.data)
          handleChatWSMessage(parsed, roomId)
        } catch (error) {
          console.error('Ошибка обработки сообщения чата:', error)
        }
      }

      ws.onerror = () => {
        if (!settled) {
          clearTimeout(connectTimeout)
          settled = true
          reject(new Error('Не удалось подключиться к чату'))
        }
      }

      ws.onclose = (event) => {
        clearTimeout(connectTimeout)
        stopChatPing()

        if (chatIntentionalClose || event.code === 1000) {
          if (!isViewingVoiceRoom()) chatWsStatus.value = 'disconnected'
          return
        }

        if (event.code === 4004 || event.code === 4003 || event.code === 4404 || event.code === 4403) {
          chatWsStatus.value = 'disconnected'
          return
        }

        if (activeChatRoomId.value === roomId && chatReconnectAttempts < 6) {
          chatReconnectAttempts += 1
          chatWsStatus.value = 'reconnecting'
          const delay = Math.min(15000, 1000 * Math.pow(2, chatReconnectAttempts - 1))
          chatReconnectTimer = setTimeout(() => {
            if (!chatIntentionalClose && activeChatRoomId.value === roomId) {
              openSeparateChatWebSocket(roomId).catch(() => {})
            }
          }, delay)
        } else {
          chatWsStatus.value = 'disconnected'
        }
      }
    })
  }

  // ---- Public Session Actions ----

  /**
   * Open a text chat room in the Workspace.
   * If a voice call is active in ANOTHER room, the voice connection stays alive!
   * If opening the SAME room as the active voice channel, reuses the single voice socket.
   */
  const openChatRoom = async (roomId) => {
    if (!roomId) return { success: false, error: 'Не указана комната' }

    // Clear unread count for this room
    unreadChatCount.value = 0
    if (unreadByRoom.value[roomId]) {
      unreadByRoom.value = { ...unreadByRoom.value, [roomId]: 0 }
    }

    // Clear typing timers from previous room
    for (const timer of typingTimers.values()) clearTimeout(timer)
    typingTimers.clear()
    typingUsers.value = []

    // Case 1: Same room as active voice room -> reuse single socket!
    if (activeVoiceRoomId.value === roomId && websocket.value) {
      closeChatSocketOnly()
      activeChatRoomId.value = roomId
      activeChatRoomMeta.value = activeVoiceRoomMeta.value
      chatParticipants.value = participants.value
      messages.value = [...voiceRoomMessagesCache]
      pinnedMessages.value = [...voiceRoomPinnedCache]
      chatWsStatus.value = wsStatus.value
      isChatOpen.value = true
      return { success: true }
    }

    // Case 2: Already connected to this exact chat room
    if (
      activeChatRoomId.value === roomId &&
      chatSocket &&
      chatSocket.readyState === WebSocket.OPEN
    ) {
      isChatOpen.value = true
      return { success: true }
    }

    // Case 3: Open separate chat WS without touching active voice call
    activeChatRoomId.value = roomId
    activeChatRoomMeta.value = null
    chatParticipants.value = []
    messages.value = []
    pinnedMessages.value = []
    isChatOpen.value = true
    chatReconnectAttempts = 0

    try {
      await openSeparateChatWebSocket(roomId)
      return { success: true }
    } catch (error) {
      console.error('Ошибка открытия чата:', error)
      return { success: false, error: error.message }
    }
  }

  const closeChatRoom = () => {
    closeChatSocketOnly()
    for (const timer of typingTimers.values()) clearTimeout(timer)
    typingTimers.clear()

    activeChatRoomId.value = null
    activeChatRoomMeta.value = null
    chatParticipants.value = []
    messages.value = []
    pinnedMessages.value = []
    typingUsers.value = []
    chatWsStatus.value = 'disconnected'
    isChatOpen.value = false
  }

  /**
   * Connect to a voice/video channel (Discord-style).
   * Preserves any separate open text chat if activeChatRoomId is another room (unless syncChat=true).
   */
  const connectVoiceChannel = async (
    roomId,
    { video = false, audio = true, syncChat = false } = {},
  ) => {
    if (!roomId) return { success: false, error: 'Не указан канал' }

    // If already in this exact voice channel and connected, just return
    if (
      activeVoiceRoomId.value === roomId &&
      isInMediaCall.value &&
      websocket.value?.readyState === WebSocket.OPEN
    ) {
      if (syncChat) {
        await openChatRoom(roomId)
      }
      return { success: true }
    }

    // Leave any previous voice channel (without closing a separate open text chat!)
    if (activeVoiceRoomId.value) {
      leaveVoiceChannel({ silent: true })
    }

    // If user currently has chatSocket open for THIS same roomId, close chatSocket to avoid 2 sockets!
    const wasViewingThisRoom = activeChatRoomId.value === roomId
    if (wasViewingThisRoom && chatSocket) {
      closeChatSocketOnly()
    }

    voiceIntentionalClose = false
    voiceReconnectAttempts = 0
    activeVoiceRoomId.value = roomId
    activeVoiceRoomMeta.value = null
    participants.value = []
    voiceRoomMessagesCache = []
    voiceRoomPinnedCache = []

    if (syncChat || wasViewingThisRoom) {
      activeChatRoomId.value = roomId
      chatParticipants.value = []
      messages.value = []
      pinnedMessages.value = []
    }

    await globalStore.loadConfig()
    attachDeviceChangeListener()

    if (video || audio) {
      const mediaResult = await initializeLocalMedia({ video, audio })
      if (mediaResult.success) {
        isInMediaCall.value = true
      } else {
        // Still allow joining voice channel in listen-only mode
        isInMediaCall.value = true
        isVideoEnabled.value = false
        isAudioEnabled.value = false
        globalStore.addNotification(
          `${mediaResult.error} Вы подключены в режиме прослушивания.`,
          'warning',
          5000,
        )
      }
    } else {
      isInMediaCall.value = true
      isVideoEnabled.value = false
      isAudioEnabled.value = false
    }

    try {
      await openVoiceWebSocket(roomId)
      await enumerateDevices()
      startStatsPolling()
      playJoinSound()
      return { success: true }
    } catch (error) {
      console.error('Ошибка подключения к голосовому каналу:', error)
      isInMediaCall.value = false
      activeVoiceRoomId.value = null
      wsStatus.value = 'disconnected'
      globalStore.addNotification(
        error.message || 'Не удалось подключиться к голосовому каналу',
        'error',
        5000,
      )
      return { success: false, error: error.message }
    }
  }

  /**
   * Leave the active voice channel completely (disconnects voice WS + WebRTC + local media).
   * If user is viewing a different text chat in Workspace, that text chat stays connected!
   */
  const leaveVoiceChannel = ({ silent = false } = {}) => {
    const wasInVoice = Boolean(activeVoiceRoomId.value || isInMediaCall.value)
    const oldVoiceRoomId = activeVoiceRoomId.value
    const wasViewingSameRoom = oldVoiceRoomId && activeChatRoomId.value === oldVoiceRoomId

    voiceIntentionalClose = true
    voiceReconnectAttempts = 0
    if (voiceReconnectTimer) {
      clearTimeout(voiceReconnectTimer)
      voiceReconnectTimer = null
    }
    stopVoicePing()
    stopStatsPolling()
    closeAllPeerConnections()
    stopLocalMedia()
    clearAllVad()

    if (websocket.value) {
      try {
        websocket.value.onopen = null
        websocket.value.onmessage = null
        websocket.value.onerror = null
        websocket.value.onclose = null
        websocket.value.close(1000, 'Left voice channel')
      } catch {
        // ignore
      }
      websocket.value = null
    }

    activeVoiceRoomId.value = null
    activeVoiceRoomMeta.value = null
    wsStatus.value = 'disconnected'
    isInMediaCall.value = false
    isHandRaised.value = false
    participants.value = []
    floatingReactions.value = []
    voiceRoomMessagesCache = []
    voiceRoomPinnedCache = []

    if (wasViewingSameRoom) {
      activeChatRoomId.value = null
      activeChatRoomMeta.value = null
      chatParticipants.value = []
      messages.value = []
      pinnedMessages.value = []
      typingUsers.value = []
      chatWsStatus.value = 'disconnected'
    }

    if (wasInVoice && !silent) {
      playLeaveSound()
    }
  }

  /**
   * Unified single-room entry (used by VideoCall.vue for guest rooms / standalone calls).
   */
  const connectToRoom = async (roomId, { joinMedia = true, video = true, audio = true } = {}) => {
    if (!roomId) {
      return { success: false, error: 'Не указан идентификатор комнаты' }
    }

    // If already connected to this room as active voice room, reuse connection!
    if (
      activeVoiceRoomId.value === roomId &&
      websocket.value &&
      websocket.value.readyState === WebSocket.OPEN
    ) {
      activeChatRoomId.value = roomId
      activeChatRoomMeta.value = activeVoiceRoomMeta.value
      chatParticipants.value = participants.value
      messages.value = [...voiceRoomMessagesCache]
      pinnedMessages.value = [...voiceRoomPinnedCache]
      chatWsStatus.value = wsStatus.value
      return { success: true }
    }

    disconnect()
    voiceIntentionalClose = false
    activeVoiceRoomId.value = roomId
    activeChatRoomId.value = roomId

    await globalStore.loadConfig()
    attachDeviceChangeListener()

    if (joinMedia) {
      if (video || audio) {
        const mediaResult = await initializeLocalMedia({ video, audio })
        if (mediaResult.success) {
          isInMediaCall.value = true
        } else {
          isInMediaCall.value = false
          isVideoEnabled.value = false
          isAudioEnabled.value = false
          globalStore.addNotification(
            `${mediaResult.error} Вы вошли в режиме чата.`,
            'warning',
            6000,
          )
        }
      } else {
        isInMediaCall.value = true
        isVideoEnabled.value = false
        isAudioEnabled.value = false
      }
    } else {
      isInMediaCall.value = false
      isVideoEnabled.value = false
      isAudioEnabled.value = false
    }

    try {
      await openVoiceWebSocket(roomId)
      await enumerateDevices()
      startStatsPolling()
      if (isInMediaCall.value) {
        playJoinSound()
      }
      return { success: true }
    } catch (error) {
      console.error('Ошибка подключения к комнате:', error)
      wsStatus.value = 'disconnected'
      chatWsStatus.value = 'disconnected'
      globalStore.addNotification(error.message || 'Не удалось подключиться к комнате', 'error', 5000)
      return { success: false, error: error.message }
    }
  }

  const joinMediaCall = async ({ video = true, audio = true } = {}) => {
    // If user is currently in a text chat room with only chatSocket open, promote it to voice room
    if (!websocket.value && activeChatRoomId.value) {
      return connectVoiceChannel(activeChatRoomId.value, { video, audio, syncChat: true })
    }

    if (video || audio) {
      const result = await initializeLocalMedia({ video, audio })
      if (!result.success) {
        globalStore.addNotification(result.error, 'warning', 5000)
        isVideoEnabled.value = false
        isAudioEnabled.value = false
      }
    } else {
      isVideoEnabled.value = false
      isAudioEnabled.value = false
    }

    isInMediaCall.value = true
    broadcastMediaState()
    syncAllPeerConnections()
    startStatsPolling()
    playJoinSound()
    return { success: true }
  }

  const leaveMediaCall = () => {
    closeAllPeerConnections()
    stopLocalMedia()
    clearAllVad()
    isInMediaCall.value = false
    isHandRaised.value = false
    broadcastMediaState()
    stopStatsPolling()
    playLeaveSound()
  }

  // ---- Media Controls ----
  const toggleAudio = async () => {
    const existingTrack = localStream.value?.getAudioTracks()[0]
    if (existingTrack && existingTrack.readyState === 'live') {
      existingTrack.enabled = !existingTrack.enabled
      isAudioEnabled.value = existingTrack.enabled
      playMuteSound(!isAudioEnabled.value)
      broadcastMediaState()
      return isAudioEnabled.value
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: buildAudioConstraint(selectedAudioInput.value || undefined),
        video: false,
      })
      const newTrack = stream.getAudioTracks()[0]
      if (!newTrack) return false

      if (localStream.value) {
        const tracks = [...localStream.value.getVideoTracks(), newTrack]
        localStream.value = markRaw(new MediaStream(tracks))
      } else {
        localStream.value = markRaw(new MediaStream([newTrack]))
      }

      isAudioEnabled.value = true
      attachVadStream('__local__', localStream.value)
      await updateTrackOnAllPeers('audio', newTrack, localStream.value)
      playMuteSound(false)
      broadcastMediaState()
      await enumerateDevices()
      return true
    } catch (error) {
      globalStore.addNotification(mediaService.getMediaErrorMessage(error), 'error', 4500)
      return false
    }
  }

  const toggleVideo = async () => {
    const existingTrack = localStream.value?.getVideoTracks()[0]
    if (existingTrack && existingTrack.readyState === 'live') {
      existingTrack.enabled = !existingTrack.enabled
      isVideoEnabled.value = existingTrack.enabled
      broadcastMediaState()
      return isVideoEnabled.value
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: buildVideoConstraint(selectedVideoInput.value || undefined),
        audio: false,
      })
      const newTrack = stream.getVideoTracks()[0]
      if (!newTrack) return false

      if (localStream.value) {
        const tracks = [...localStream.value.getAudioTracks(), newTrack]
        localStream.value = markRaw(new MediaStream(tracks))
      } else {
        localStream.value = markRaw(new MediaStream([newTrack]))
      }

      isVideoEnabled.value = true
      if (!isScreenSharing.value) {
        await updateTrackOnAllPeers('video', newTrack, localStream.value)
      }
      broadcastMediaState()
      await enumerateDevices()
      return true
    } catch (error) {
      globalStore.addNotification(mediaService.getMediaErrorMessage(error), 'error', 4500)
      return false
    }
  }

  const stopScreenShare = async () => {
    if (screenStream.value) {
      screenStream.value.getTracks().forEach((track) => {
        track.onended = null
        track.stop()
      })
      screenStream.value = null
    }

    isScreenSharing.value = false
    const camTrack = localStream.value?.getVideoTracks()[0] || null
    await updateTrackOnAllPeers('video', camTrack, localStream.value)
    broadcastMediaState()
  }

  const toggleScreenShare = async () => {
    if (isScreenSharing.value) {
      await stopScreenShare()
      return false
    }

    if (!navigator.mediaDevices?.getDisplayMedia) {
      globalStore.addNotification(
        'Демонстрация экрана не поддерживается в этом браузере',
        'error',
        4500,
      )
      return false
    }

    try {
      const displayStream = await navigator.mediaDevices.getDisplayMedia({
        video: { cursor: 'always' },
        audio: false,
      })
      const screenTrack = displayStream.getVideoTracks()[0]
      if (!screenTrack) return false

      screenStream.value = markRaw(displayStream)
      isScreenSharing.value = true

      screenTrack.onended = () => {
        stopScreenShare()
      }

      await updateTrackOnAllPeers('video', screenTrack, displayStream)
      broadcastMediaState()
      return true
    } catch (error) {
      if (error?.name !== 'NotAllowedError' && error?.name !== 'AbortError') {
        globalStore.addNotification('Не удалось начать демонстрацию экрана', 'error', 4000)
      }
      return false
    }
  }

  const toggleHandRaised = () => {
    isHandRaised.value = !isHandRaised.value
    broadcastMediaState()
    return isHandRaised.value
  }

  const switchDevice = async (kind, deviceId) => {
    if (!deviceId) return false

    if (kind === 'audiooutput' || kind === 'audioOutput') {
      selectedAudioOutput.value = deviceId
      return true
    }

    if (kind === 'audioinput' || kind === 'audio') {
      selectedAudioInput.value = deviceId
      if (!isInMediaCall.value) return true
      try {
        const stream = await navigator.mediaDevices.getUserMedia({
          audio: {
            deviceId: { exact: deviceId },
            echoCancellation: true,
            noiseSuppression: true,
            autoGainControl: true,
          },
          video: false,
        })
        const newTrack = stream.getAudioTracks()[0]
        if (!newTrack) return false
        newTrack.enabled = isAudioEnabled.value

        const oldVideoTracks = localStream.value ? localStream.value.getVideoTracks() : []
        if (localStream.value) {
          localStream.value.getAudioTracks().forEach((t) => t.stop())
        }
        localStream.value = markRaw(new MediaStream([...oldVideoTracks, newTrack]))
        attachVadStream('__local__', localStream.value)
        await updateTrackOnAllPeers('audio', newTrack, localStream.value)
        return true
      } catch {
        globalStore.addNotification('Не удалось переключить микрофон', 'error', 4000)
        return false
      }
    }

    if (kind === 'videoinput' || kind === 'video') {
      selectedVideoInput.value = deviceId
      if (!isInMediaCall.value) return true
      try {
        const stream = await navigator.mediaDevices.getUserMedia({
          video: {
            deviceId: { exact: deviceId },
            width: { ideal: 1280, max: 1920 },
            height: { ideal: 720, max: 1080 },
          },
          audio: false,
        })
        const newTrack = stream.getVideoTracks()[0]
        if (!newTrack) return false
        newTrack.enabled = isVideoEnabled.value

        const oldAudioTracks = localStream.value ? localStream.value.getAudioTracks() : []
        if (localStream.value) {
          localStream.value.getVideoTracks().forEach((t) => t.stop())
        }
        localStream.value = markRaw(new MediaStream([...oldAudioTracks, newTrack]))

        if (!isScreenSharing.value) {
          await updateTrackOnAllPeers('video', newTrack, localStream.value)
        }
        return true
      } catch {
        globalStore.addNotification('Не удалось переключить камеру', 'error', 4000)
        return false
      }
    }

    return false
  }

  // ---- Chat, Files, Voice Messages, Pinning & Search ----
  const sendChatMessage = (text, replyToId = null) => {
    const cleaned = typeof text === 'string' ? text.trim() : ''
    if (!cleaned) return false

    const payload = {
      type: 'chat_message',
      text: cleaned.slice(0, 4000),
    }
    if (replyToId) {
      payload.reply_to_id = replyToId
    }

    const sent = sendChatWS(payload)
    if (sent) {
      sendTyping(false)
    }
    return sent
  }

  const uploadMessageAttachment = async (
    roomId,
    file,
    { text = '', attachmentType = null, voiceDuration = null, replyToId = null, onProgress = null } = {},
  ) => {
    const targetRoomId = roomId || activeChatRoomId.value || activeVoiceRoomId.value
    if (!targetRoomId || !file) {
      return { success: false, error: 'Не выбран файл или комната' }
    }

    const maxMb = globalStore.config?.max_upload_mb || 20
    if (file.size > maxMb * 1024 * 1024) {
      const err = `Размер файла превышает лимит ${maxMb} МБ`
      globalStore.addNotification(err, 'error', 4500)
      return { success: false, error: err }
    }

    const detectedType =
      attachmentType ||
      (file.type && file.type.startsWith('image/') ? 'image' : 'file')

    const formData = new FormData()
    formData.append('file', file, file.name || (detectedType === 'voice' ? 'voice.webm' : 'file'))
    if (text && text.trim()) {
      formData.append('text', text.trim().slice(0, 4000))
    }
    formData.append('attachment_type', detectedType)
    if (voiceDuration !== null && voiceDuration !== undefined) {
      formData.append('voice_duration', String(voiceDuration))
    }
    if (replyToId) {
      formData.append('reply_to_id', String(replyToId))
    }
    formData.append('sender_id', localParticipantId.value)
    formData.append('sender_name', globalStore.displayName || 'Участник')
    formData.append('avatar_color', globalStore.avatarColor || '#7c3aed')

    try {
      const response = await roomsAPI.uploadAttachment(targetRoomId, formData, onProgress)
      const createdMessage = response.data?.message || response.data
      if (createdMessage?.id) {
        applyChatMessageEvent(createdMessage, targetRoomId)
      }
      return { success: true, message: createdMessage }
    } catch (error) {
      const errorMessage = apiUtils.getErrorMessage(error, 'Не удалось загрузить файл')
      globalStore.addNotification(errorMessage, 'error', 5000)
      return { success: false, error: errorMessage }
    }
  }

  const togglePinMessage = async (messageId, roomIdOverride = null) => {
    if (!messageId) return { success: false }

    // Prefer WS for instant broadcast if connected to the target chat
    if (!roomIdOverride && sendChatWS({ type: 'pin_message', message_id: messageId })) {
      return { success: true }
    }

    const targetRoomId = roomIdOverride || activeChatRoomId.value || activeVoiceRoomId.value
    if (!targetRoomId) return { success: false, error: 'Комната не выбрана' }

    try {
      const response = await roomsAPI.pinMessage(targetRoomId, messageId)
      const updated = response.data?.message
      if (updated) {
        applyMessagePinnedEvent(
          {
            message_id: updated.id,
            is_pinned: updated.is_pinned,
            pinned_by: updated.pinned_by,
          },
          targetRoomId,
        )
      }
      return { success: true, message: updated }
    } catch (error) {
      const errorMessage = apiUtils.getErrorMessage(error, 'Не удалось закрепить сообщение')
      globalStore.addNotification(errorMessage, 'error', 4000)
      return { success: false, error: errorMessage }
    }
  }

  const searchMessages = async (roomId, query) => {
    const targetRoomId = roomId || activeChatRoomId.value || activeVoiceRoomId.value
    if (!targetRoomId) return { success: false, messages: [] }

    try {
      const response = await roomsAPI.getMessages(targetRoomId, { q: query })
      const list = Array.isArray(response.data?.messages)
        ? response.data.messages
        : Array.isArray(response.data)
          ? response.data
          : []
      return { success: true, messages: list }
    } catch (error) {
      return {
        success: false,
        messages: [],
        error: apiUtils.getErrorMessage(error, 'Ошибка поиска сообщений'),
      }
    }
  }

  const toggleChatReaction = (messageId, emoji) => {
    if (!messageId || !emoji) return false
    return sendChatWS({
      type: 'chat_reaction',
      message_id: messageId,
      emoji,
    })
  }

  const sendTyping = (isTyping) => {
    const now = Date.now()
    if (isTyping) {
      if (now - lastTypingSentAt < 2000) return
      lastTypingSentAt = now
    } else {
      lastTypingSentAt = 0
    }
    sendChatWS({
      type: 'typing',
      is_typing: Boolean(isTyping),
    })
  }

  const sendCallReaction = (emoji) => {
    if (!emoji) return false
    return sendVoiceWS({
      type: 'call_reaction',
      emoji,
    })
  }

  const updateProfile = (displayName) => {
    if (displayName && displayName.trim()) {
      globalStore.setDisplayName(displayName)
    }
    const payload = {
      type: 'update_profile',
      display_name: globalStore.displayName,
      avatar_color: globalStore.avatarColor,
    }
    const sentVoice = sendVoiceWS(payload)
    const sentChat = chatSocket && chatSocket.readyState === WebSocket.OPEN ? sendChatWS(payload) : false
    return sentVoice || sentChat
  }

  const setChatOpen = (open) => {
    isChatOpen.value = Boolean(open)
    if (isChatOpen.value) {
      unreadChatCount.value = 0
      if (activeChatRoomId.value && unreadByRoom.value[activeChatRoomId.value]) {
        unreadByRoom.value = { ...unreadByRoom.value, [activeChatRoomId.value]: 0 }
      }
    }
  }

  // ---- Full Teardown ----
  const disconnect = () => {
    leaveVoiceChannel({ silent: true })
    closeChatRoom()
    detachDeviceChangeListener()
    unreadChatCount.value = 0
  }

  return {
    // Voice / Call State
    localStream,
    screenStream,
    isVideoEnabled,
    isAudioEnabled,
    isScreenSharing,
    isHandRaised,
    isInMediaCall,
    websocket,
    wsStatus,
    localParticipantId,
    activeVoiceRoomId,
    activeVoiceRoomMeta,
    roomMeta,
    participants,

    // Chat State (decoupled)
    activeChatRoomId,
    activeChatRoomMeta,
    chatParticipants,
    chatWsStatus,
    messages,
    pinnedMessages,
    typingUsers,
    unreadChatCount,
    unreadByRoom,
    isChatOpen,
    floatingReactions,

    // Devices & Stats
    selectedAudioInput,
    selectedVideoInput,
    selectedAudioOutput,
    availableDevices,
    connectionStats,

    // Discord Audio State
    participantVolumes,
    speakingPeers,
    isLocalSpeaking,
    isPushToTalk,
    pttKey,
    isPttActive,

    // Computed
    hasLocalVideo,
    hasRemoteParticipants,
    activeCallParticipants,
    totalParticipantCount,
    connectionState,
    isConnected,

    // Actions — Devices & Media
    enumerateDevices,
    initializeLocalMedia,
    stopLocalMedia,

    // Actions — Voice & Chat Sessions
    connectToRoom,
    connectVoiceChannel,
    leaveVoiceChannel,
    openChatRoom,
    closeChatRoom,
    joinMediaCall,
    leaveMediaCall,

    // Actions — Controls & Audio
    toggleAudio,
    toggleVideo,
    toggleScreenShare,
    toggleHandRaised,
    switchDevice,
    setParticipantVolume,
    getParticipantVolume,
    setPushToTalk,
    setPttKey,
    setPttActive,

    // Actions — Chat, Uploads, Pin & Search
    sendChatMessage,
    uploadMessageAttachment,
    togglePinMessage,
    searchMessages,
    toggleChatReaction,
    sendTyping,
    sendCallReaction,
    updateProfile,
    setChatOpen,

    // Teardown
    disconnect,
    endCall: disconnect,
  }
})
