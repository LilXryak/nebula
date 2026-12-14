<template>
  <div
    class="mx-2.5 mb-2.5 p-3 rounded-2xl bg-gradient-to-br from-emerald-500/15 via-slate-900/80 to-violet-600/15 dark:from-emerald-500/15 dark:via-[#0f1424]/95 dark:to-violet-600/15 border border-emerald-500/30 backdrop-blur-xl shadow-lg"
  >
    <!-- Top row: Status + Channel Name + Expand -->
    <div class="flex items-center justify-between gap-2 mb-2.5">
      <button
        type="button"
        @click="$emit('expand')"
        class="min-w-0 flex-1 text-left group"
        title="Развернуть голосовой/видео канал"
      >
        <div class="flex items-center gap-1.5">
          <span
            class="w-2 h-2 rounded-full shrink-0"
            :class="
              webrtcStore.wsStatus === 'connected'
                ? 'bg-emerald-400 animate-pulse'
                : 'bg-amber-400 animate-pulse'
            "
          ></span>
          <span class="text-[11px] font-bold uppercase tracking-wider text-emerald-600 dark:text-emerald-400">
            Голос подключён
          </span>
        </div>
        <p class="text-xs font-semibold text-slate-900 dark:text-white truncate mt-0.5 group-hover:text-violet-500 dark:group-hover:text-violet-300 transition">
          {{ channelName }}
        </p>
      </button>

      <button
        type="button"
        @click="$emit('expand')"
        class="p-1.5 rounded-lg bg-slate-200/80 dark:bg-white/10 hover:bg-violet-600 hover:text-white text-slate-700 dark:text-slate-200 transition shrink-0"
        title="Развернуть видео и сетку"
      >
        <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 8V4m0 0h4M4 4l5 5m11-1V4m0 0h-4m4 0l-5 5M4 16v4m0 0h4m-4 0l5-5m11 5l-5-5m5 5v-4m0 4h-4" />
        </svg>
      </button>
    </div>

    <!-- PTT hint if enabled -->
    <div
      v-if="webrtcStore.isPushToTalk"
      class="mb-2 px-2 py-1 rounded-lg text-[10px] font-semibold flex items-center justify-between border"
      :class="
        webrtcStore.isPttActive
          ? 'bg-emerald-500/20 text-emerald-300 border-emerald-400/40'
          : 'bg-slate-900/40 text-slate-300 border-white/10'
      "
    >
      <span>{{ webrtcStore.isPttActive ? '🎙️ Передача (PTT)' : 'Рация (Пробел)' }}</span>
      <span class="opacity-75">PTT</span>
    </div>

    <!-- Quick Controls Row -->
    <div class="grid grid-cols-4 gap-1.5">
      <!-- Mic -->
      <button
        type="button"
        @click="webrtcStore.toggleAudio()"
        class="h-8 rounded-xl flex items-center justify-center transition"
        :class="
          webrtcStore.isAudioEnabled
            ? 'bg-slate-200/80 dark:bg-white/10 hover:bg-slate-300/80 dark:hover:bg-white/15 text-slate-800 dark:text-white'
            : 'bg-rose-500/90 hover:bg-rose-500 text-white'
        "
        :title="webrtcStore.isAudioEnabled ? 'Выключить микрофон' : 'Включить микрофон'"
      >
        <svg v-if="webrtcStore.isAudioEnabled" class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z" />
        </svg>
        <svg v-else class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5.586 15H4a1 1 0 01-1-1v-4a1 1 0 011-1h1.586l4.707-4.707C10.923 3.663 12 4.109 12 5v14c0 .891-1.077 1.337-1.707.707L5.586 15zM17 14l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2" />
        </svg>
      </button>

      <!-- Camera -->
      <button
        type="button"
        @click="webrtcStore.toggleVideo()"
        class="h-8 rounded-xl flex items-center justify-center transition"
        :class="
          webrtcStore.isVideoEnabled
            ? 'bg-violet-600 text-white shadow-sm shadow-violet-600/30'
            : 'bg-slate-200/80 dark:bg-white/10 hover:bg-slate-300/80 dark:hover:bg-white/15 text-slate-800 dark:text-white'
        "
        :title="webrtcStore.isVideoEnabled ? 'Выключить камеру' : 'Включить камеру'"
      >
        <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 10l4.553-2.276A1 1 0 0121 8.618v6.764a1 1 0 01-1.447.894L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z" />
        </svg>
      </button>

      <!-- Screen Share -->
      <button
        type="button"
        @click="webrtcStore.toggleScreenShare()"
        class="h-8 rounded-xl flex items-center justify-center transition"
        :class="
          webrtcStore.isScreenSharing
            ? 'bg-cyan-500 text-white shadow-sm shadow-cyan-500/30'
            : 'bg-slate-200/80 dark:bg-white/10 hover:bg-slate-300/80 dark:hover:bg-white/15 text-slate-800 dark:text-white'
        "
        :title="webrtcStore.isScreenSharing ? 'Остановить экран' : 'Поделиться экраном'"
      >
        <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9.75 17L9 20l-1 1h8l-1-1-.75-3M3 13h18M5 17h14a2 2 0 002-2V5a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
        </svg>
      </button>

      <!-- Disconnect Voice -->
      <button
        type="button"
        @click="disconnectVoice"
        class="h-8 rounded-xl flex items-center justify-center bg-rose-500 hover:bg-rose-600 text-white shadow-sm shadow-rose-500/30 transition"
        title="Отключиться от голосового канала"
      >
        <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M16 8l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2M5 3a2 2 0 00-2 2v1c0 8.284 6.716 15 15 15h1a2 2 0 002-2v-3.28a1 1 0 00-.684-.948l-4.493-1.498a1 1 0 00-1.21.502l-1.13 2.257a11.042 11.042 0 01-5.516-5.517l2.257-1.128a1 1 0 00.502-1.21L9.228 3.683A1 1 0 008.279 3H5z" />
        </svg>
      </button>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useWebRTCStore } from '../stores/webrtc'

const emit = defineEmits(['expand', 'disconnected'])
const webrtcStore = useWebRTCStore()

const channelName = computed(() => {
  return (
    webrtcStore.activeVoiceRoomMeta?.name ||
    webrtcStore.roomMeta?.name ||
    'Голосовой канал'
  )
})

const disconnectVoice = () => {
  if (typeof webrtcStore.leaveVoiceChannel === 'function') {
    webrtcStore.leaveVoiceChannel()
  } else {
    webrtcStore.leaveMediaCall()
  }
  emit('disconnected')
}
</script>
