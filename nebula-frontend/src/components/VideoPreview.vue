<template>
  <div class="space-y-4">
    <!-- Video preview container -->
    <div
      class="relative aspect-video w-full rounded-2xl overflow-hidden bg-slate-950 border border-slate-200/80 dark:border-white/10 shadow-inner"
    >
      <video
        ref="videoRef"
        autoplay
        playsinline
        muted
        class="mirror w-full h-full object-cover transition-opacity duration-300"
        :class="isCameraOn && hasVideoTrack ? 'opacity-100' : 'opacity-0'"
      />

      <!-- Camera off / loading / error overlay -->
      <div
        v-if="!isCameraOn || !hasVideoTrack || errorMessage"
        class="absolute inset-0 flex flex-col items-center justify-center p-4 text-center bg-gradient-to-br from-slate-900 via-[#0f1424] to-slate-950"
      >
        <div
          v-if="isLoading"
          class="w-10 h-10 rounded-full border-2 border-violet-500/30 border-t-violet-400 animate-spin mb-3"
        ></div>
        <div
          v-else
          class="w-16 h-16 rounded-full flex items-center justify-center text-xl font-bold text-white shadow-lg mb-3"
          :style="{ backgroundColor: globalStore.avatarColor || '#7c3aed' }"
        >
          {{ initials }}
        </div>

        <p class="text-sm font-medium text-white">
          <template v-if="isLoading">Подключаем камеру и микрофон...</template>
          <template v-else-if="errorMessage">{{ errorMessage }}</template>
          <template v-else>Камера выключена</template>
        </p>
        <p v-if="!isLoading && !errorMessage" class="text-xs text-slate-400 mt-1">
          {{ globalStore.displayName || 'Участник' }}
        </p>

        <button
          v-if="errorMessage"
          type="button"
          @click="initMedia"
          class="mt-3 px-3.5 py-1.5 rounded-xl text-xs font-semibold bg-violet-600 hover:bg-violet-500 text-white transition"
        >
          Попробовать снова
        </button>
      </div>

      <!-- Status pills top-left -->
      <div class="absolute top-3 left-3 flex items-center gap-2">
        <span
          class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-medium backdrop-blur-md border"
          :class="
            isCameraOn && hasVideoTrack
              ? 'bg-emerald-500/20 text-emerald-200 border-emerald-400/30'
              : 'bg-slate-900/70 text-slate-300 border-white/10'
          "
        >
          <span
            class="w-1.5 h-1.5 rounded-full"
            :class="isCameraOn && hasVideoTrack ? 'bg-emerald-400 animate-pulse' : 'bg-slate-500'"
          ></span>
          {{ isCameraOn && hasVideoTrack ? 'Камера активна' : 'Камера выкл.' }}
        </span>
      </div>

      <!-- Quick controls overlay bottom-center -->
      <div class="absolute bottom-3 left-1/2 -translate-x-1/2 flex items-center gap-2.5">
        <button
          type="button"
          @click="toggleMic"
          class="w-10 h-10 rounded-full flex items-center justify-center backdrop-blur-xl border transition shadow-lg"
          :class="
            isMicOn
              ? 'bg-slate-900/70 hover:bg-slate-800/85 text-white border-white/15'
              : 'bg-rose-500/90 hover:bg-rose-500 text-white border-rose-400/40'
          "
          :title="isMicOn ? 'Выключить микрофон' : 'Включить микрофон'"
        >
          <svg v-if="isMicOn" class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z" />
          </svg>
          <svg v-else class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M5.586 15H4a1 1 0 01-1-1v-4a1 1 0 011-1h1.586l4.707-4.707C10.923 3.663 12 4.109 12 5v14c0 .891-1.077 1.337-1.707.707L5.586 15z" />
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M17 14l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2" />
          </svg>
        </button>

        <button
          type="button"
          @click="toggleCamera"
          class="w-10 h-10 rounded-full flex items-center justify-center backdrop-blur-xl border transition shadow-lg"
          :class="
            isCameraOn
              ? 'bg-slate-900/70 hover:bg-slate-800/85 text-white border-white/15'
              : 'bg-rose-500/90 hover:bg-rose-500 text-white border-rose-400/40'
          "
          :title="isCameraOn ? 'Выключить камеру' : 'Включить камеру'"
        >
          <svg v-if="isCameraOn" class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M15 10l4.553-2.276A1 1 0 0121 8.618v6.764a1 1 0 01-1.447.894L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z" />
          </svg>
          <svg v-else class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M15 10l4.553-2.276A1 1 0 0121 8.618v6.764a1 1 0 01-1.447.894L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2zM3 3l18 18" />
          </svg>
        </button>
      </div>
    </div>

    <!-- Live Audio Level Meter -->
    <div class="p-3 rounded-xl bg-slate-100/80 dark:bg-white/5 border border-slate-200/70 dark:border-white/10">
      <div class="flex items-center justify-between text-xs mb-1.5">
        <span class="font-medium text-slate-600 dark:text-slate-300 flex items-center gap-1.5">
          <span
            class="w-2 h-2 rounded-full transition-colors"
            :class="audioLevel > 8 && isMicOn ? 'bg-cyan-400 shadow-sm shadow-cyan-400' : 'bg-slate-400'"
          ></span>
          Уровень микрофона
        </span>
        <span class="font-mono text-[11px] text-slate-500 dark:text-slate-400">
          {{ isMicOn ? `${Math.round(audioLevel)}%` : 'Выкл' }}
        </span>
      </div>
      <div class="h-2 w-full rounded-full bg-slate-200 dark:bg-slate-800 overflow-hidden">
        <div
          class="h-full rounded-full transition-[width] duration-75 bg-gradient-to-r from-violet-500 via-cyan-400 to-emerald-400"
          :style="{ width: `${isMicOn ? Math.min(100, audioLevel) : 0}%` }"
        ></div>
      </div>
    </div>

    <!-- Device Selectors -->
    <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
      <div>
        <label class="block text-xs font-medium text-slate-600 dark:text-slate-400 mb-1">
          Камера
        </label>
        <select
          v-model="selectedVideoId"
          @change="handleDeviceChange"
          class="w-full px-3 py-2 text-xs sm:text-sm rounded-xl bg-white/90 dark:bg-slate-950/70 border border-slate-200 dark:border-white/10 text-slate-800 dark:text-slate-100 focus:outline-none focus:ring-2 focus:ring-violet-500/60"
        >
          <option v-if="videoDevices.length === 0" value="">Камера не найдена</option>
          <option v-for="(dev, idx) in videoDevices" :key="dev.deviceId" :value="dev.deviceId">
            {{ dev.label || `Камера ${idx + 1}` }}
          </option>
        </select>
      </div>

      <div>
        <label class="block text-xs font-medium text-slate-600 dark:text-slate-400 mb-1">
          Микрофон
        </label>
        <select
          v-model="selectedAudioId"
          @change="handleDeviceChange"
          class="w-full px-3 py-2 text-xs sm:text-sm rounded-xl bg-white/90 dark:bg-slate-950/70 border border-slate-200 dark:border-white/10 text-slate-800 dark:text-slate-100 focus:outline-none focus:ring-2 focus:ring-violet-500/60"
        >
          <option v-if="audioDevices.length === 0" value="">Микрофон не найден</option>
          <option v-for="(dev, idx) in audioDevices" :key="dev.deviceId" :value="dev.deviceId">
            {{ dev.label || `Микрофон ${idx + 1}` }}
          </option>
        </select>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount, watch } from 'vue'
import { useGlobalStore } from '../stores/global'

const props = defineProps({
  initialVideo: {
    type: Boolean,
    default: true,
  },
  initialAudio: {
    type: Boolean,
    default: true,
  },
})

const emit = defineEmits(['update:mediaState'])

const globalStore = useGlobalStore()

const videoRef = ref(null)
const isLoading = ref(false)
const errorMessage = ref('')
const isCameraOn = ref(props.initialVideo)
const isMicOn = ref(props.initialAudio)
const hasVideoTrack = ref(false)
const audioLevel = ref(0)

const videoDevices = ref([])
const audioDevices = ref([])
const selectedVideoId = ref('')
const selectedAudioId = ref('')

let currentStream = null
let audioContext = null
let analyser = null
let sourceNode = null
let rafId = null

const initials = computed(() => {
  const name = (globalStore.displayName || 'Участник').trim()
  const parts = name.split(/\s+/).filter(Boolean)
  if (parts.length >= 2) return (parts[0][0] + parts[1][0]).toUpperCase()
  return name.slice(0, 2).toUpperCase() || 'У'
})

const emitMediaState = () => {
  emit('update:mediaState', {
    video: isCameraOn.value,
    audio: isMicOn.value,
    videoDeviceId: selectedVideoId.value || undefined,
    audioDeviceId: selectedAudioId.value || undefined,
  })
}

const stopAudioAnalyser = () => {
  if (rafId) {
    cancelAnimationFrame(rafId)
    rafId = null
  }
  if (sourceNode) {
    try {
      sourceNode.disconnect()
    } catch {
      // ignore
    }
    sourceNode = null
  }
  analyser = null
  if (audioContext) {
    audioContext.close().catch(() => {})
    audioContext = null
  }
  audioLevel.value = 0
}

const startAudioAnalyser = (stream) => {
  stopAudioAnalyser()
  const audioTrack = stream?.getAudioTracks?.()[0]
  if (!audioTrack) return

  const AudioCtx = window.AudioContext || window.webkitAudioContext
  if (!AudioCtx) return

  try {
    audioContext = new AudioCtx()
    analyser = audioContext.createAnalyser()
    analyser.fftSize = 256
    analyser.smoothingTimeConstant = 0.75
    sourceNode = audioContext.createMediaStreamSource(new MediaStream([audioTrack]))
    sourceNode.connect(analyser)

    const dataArray = new Uint8Array(analyser.frequencyBinCount)

    const tick = () => {
      if (!analyser) return
      analyser.getByteTimeDomainData(dataArray)
      let sum = 0
      for (let i = 0; i < dataArray.length; i++) {
        const v = (dataArray[i] - 128) / 128
        sum += v * v
      }
      const rms = Math.sqrt(sum / dataArray.length)
      const normalized = Math.min(100, Math.round(rms * 320))
      audioLevel.value = isMicOn.value ? normalized : 0
      rafId = requestAnimationFrame(tick)
    }

    rafId = requestAnimationFrame(tick)
  } catch {
    // Web Audio API unavailable or blocked
  }
}

const stopStream = () => {
  stopAudioAnalyser()
  if (currentStream) {
    currentStream.getTracks().forEach((t) => t.stop())
    currentStream = null
  }
  if (videoRef.value) {
    videoRef.value.srcObject = null
  }
  hasVideoTrack.value = false
}

const loadDevices = async () => {
  if (!navigator.mediaDevices?.enumerateDevices) return
  try {
    const devices = await navigator.mediaDevices.enumerateDevices()
    videoDevices.value = devices.filter((d) => d.kind === 'videoinput')
    audioDevices.value = devices.filter((d) => d.kind === 'audioinput')

    if (!selectedVideoId.value && videoDevices.value.length > 0) {
      selectedVideoId.value = videoDevices.value[0].deviceId
    }
    if (!selectedAudioId.value && audioDevices.value.length > 0) {
      selectedAudioId.value = audioDevices.value[0].deviceId
    }
  } catch {
    // ignore enumeration error
  }
}

const initMedia = async () => {
  if (!navigator.mediaDevices?.getUserMedia) {
    errorMessage.value = 'Браузер не поддерживает доступ к камере и микрофону (требуется HTTPS или localhost)'
    return
  }

  isLoading.value = true
  errorMessage.value = ''
  stopStream()

  const videoConstraint = selectedVideoId.value
    ? { deviceId: { ideal: selectedVideoId.value }, width: { ideal: 1280 }, height: { ideal: 720 } }
    : { width: { ideal: 1280 }, height: { ideal: 720 } }

  const audioConstraint = selectedAudioId.value
    ? { deviceId: { ideal: selectedAudioId.value }, echoCancellation: true, noiseSuppression: true }
    : { echoCancellation: true, noiseSuppression: true }

  try {
    currentStream = await navigator.mediaDevices.getUserMedia({
      video: videoConstraint,
      audio: audioConstraint,
    })
  } catch (err) {
    // Fallback: try audio-only if camera missing
    try {
      currentStream = await navigator.mediaDevices.getUserMedia({
        video: false,
        audio: audioConstraint,
      })
      isCameraOn.value = false
    } catch (audioErr) {
      if (err?.name === 'NotAllowedError' || audioErr?.name === 'NotAllowedError') {
        errorMessage.value = 'Доступ к камере и микрофону запрещён в настройках браузера'
      } else if (err?.name === 'NotFoundError') {
        errorMessage.value = 'Камера и микрофон не обнаружены'
      } else {
        errorMessage.value = 'Не удалось получить доступ к медиаустройствам'
      }
      isLoading.value = false
      await loadDevices()
      emitMediaState()
      return
    }
  }

  const vTracks = currentStream.getVideoTracks()
  const aTracks = currentStream.getAudioTracks()

  hasVideoTrack.value = vTracks.length > 0
  vTracks.forEach((t) => {
    t.enabled = isCameraOn.value
  })
  aTracks.forEach((t) => {
    t.enabled = isMicOn.value
  })

  if (videoRef.value) {
    videoRef.value.srcObject = currentStream
  }

  await loadDevices()

  // Sync currently active track deviceIds
  const activeVideoSettings = vTracks[0]?.getSettings?.()
  if (activeVideoSettings?.deviceId) selectedVideoId.value = activeVideoSettings.deviceId
  const activeAudioSettings = aTracks[0]?.getSettings?.()
  if (activeAudioSettings?.deviceId) selectedAudioId.value = activeAudioSettings.deviceId

  startAudioAnalyser(currentStream)
  isLoading.value = false
  emitMediaState()
}

const toggleCamera = () => {
  isCameraOn.value = !isCameraOn.value
  if (currentStream) {
    currentStream.getVideoTracks().forEach((t) => {
      t.enabled = isCameraOn.value
    })
  }
  emitMediaState()
}

const toggleMic = () => {
  isMicOn.value = !isMicOn.value
  if (currentStream) {
    currentStream.getAudioTracks().forEach((t) => {
      t.enabled = isMicOn.value
    })
  }
  if (!isMicOn.value) audioLevel.value = 0
  emitMediaState()
}

const handleDeviceChange = () => {
  initMedia()
}

watch(
  () => [props.initialVideo, props.initialAudio],
  ([v, a]) => {
    isCameraOn.value = v
    isMicOn.value = a
    if (currentStream) {
      currentStream.getVideoTracks().forEach((t) => (t.enabled = v))
      currentStream.getAudioTracks().forEach((t) => (t.enabled = a))
    }
  }
)

onMounted(() => {
  initMedia()
})

onBeforeUnmount(() => {
  stopStream()
})
</script>
