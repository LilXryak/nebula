<template>
  <aside
    class="glass-panel flex flex-col h-full bg-white/90 dark:bg-[#0f1424]/90 backdrop-blur-2xl border-l border-slate-200/80 dark:border-white/10 text-slate-900 dark:text-white"
  >
    <!-- Header -->
    <div class="flex items-center justify-between px-4 py-3.5 border-b border-slate-200/80 dark:border-white/10 shrink-0">
      <div class="flex items-center gap-2.5">
        <div class="w-8 h-8 rounded-xl bg-violet-500/15 text-violet-600 dark:text-violet-300 flex items-center justify-center">
          <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0z" />
          </svg>
        </div>
        <div>
          <h3 class="text-sm font-semibold leading-tight">
            Участники
            <span class="ml-1 text-xs font-normal text-slate-500 dark:text-slate-400">
              ({{ totalCount }})
            </span>
          </h3>
          <p v-if="maxParticipants" class="text-[11px] text-slate-500 dark:text-slate-400">
            Лимит комнаты: {{ maxParticipants }}
          </p>
        </div>
      </div>

      <button
        v-if="showClose"
        type="button"
        @click="$emit('close')"
        class="p-1.5 rounded-lg text-slate-500 hover:text-slate-900 dark:text-slate-400 dark:hover:text-white hover:bg-slate-200/70 dark:hover:bg-white/10 transition"
        aria-label="Закрыть панель участников"
      >
        <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
        </svg>
      </button>
    </div>

    <!-- Invite Quick Block -->
    <div
      v-if="roomCode"
      class="mx-3 mt-3 p-3 rounded-2xl bg-gradient-to-br from-violet-600/10 to-cyan-500/10 border border-violet-500/20 shrink-0"
    >
      <div class="flex items-center justify-between mb-2">
        <span class="text-[11px] font-semibold uppercase tracking-wider text-violet-700 dark:text-violet-300">
          Пригласить в комнату
        </span>
        <span class="font-mono text-xs font-bold tracking-widest text-slate-800 dark:text-white">
          {{ roomCode }}
        </span>
      </div>
      <div class="flex gap-2">
        <button
          type="button"
          @click="copyCode"
          class="flex-1 py-1.5 px-2.5 rounded-xl text-xs font-medium transition flex items-center justify-center gap-1.5"
          :class="
            codeCopied
              ? 'bg-emerald-500 text-white'
              : 'bg-white/80 dark:bg-white/10 hover:bg-white dark:hover:bg-white/15 text-slate-700 dark:text-slate-200 border border-slate-200/70 dark:border-white/10'
          "
        >
          <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
          </svg>
          {{ codeCopied ? 'Скопировано' : 'Код' }}
        </button>
        <button
          type="button"
          @click="copyLink"
          class="flex-1 py-1.5 px-2.5 rounded-xl text-xs font-medium transition flex items-center justify-center gap-1.5"
          :class="
            linkCopied
              ? 'bg-emerald-500 text-white'
              : 'bg-violet-600 hover:bg-violet-500 text-white shadow-sm shadow-violet-600/30'
          "
        >
          <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1" />
          </svg>
          {{ linkCopied ? 'Скопировано' : 'Ссылка' }}
        </button>
      </div>
    </div>

    <!-- Participants List -->
    <div class="flex-1 overflow-y-auto p-3 space-y-2">
      <!-- Local User -->
      <div
        class="p-2.5 rounded-2xl border transition-all"
        :class="
          webrtcStore.isLocalSpeaking
            ? 'bg-emerald-500/10 border-emerald-400/60 ring-1 ring-emerald-400/40'
            : 'bg-violet-500/10 border-violet-500/20'
        "
      >
        <div class="flex items-center gap-3">
          <div
            class="w-9 h-9 rounded-full shrink-0 flex items-center justify-center text-xs font-bold text-white shadow-sm transition-all"
            :class="webrtcStore.isLocalSpeaking ? 'ring-2 ring-emerald-400 shadow-emerald-500/40' : ''"
            :style="{ backgroundColor: globalStore.avatarColor || '#7c3aed' }"
          >
            {{ getInitials(globalStore.displayName) }}
          </div>

          <div class="min-w-0 flex-1">
            <div v-if="isEditingName" class="flex items-center gap-1.5">
              <input
                v-model="nameDraft"
                type="text"
                maxlength="40"
                @keyup.enter="saveName"
                @keyup.esc="isEditingName = false"
                class="w-full px-2 py-1 text-xs rounded-lg bg-white dark:bg-slate-950 border border-violet-500/50 focus:outline-none"
              />
              <button
                type="button"
                @click="saveName"
                class="px-2 py-1 text-[11px] font-semibold rounded-lg bg-violet-600 text-white"
              >
                OK
              </button>
            </div>
            <div v-else class="flex items-center gap-1.5">
              <p class="text-sm font-semibold truncate">{{ globalStore.displayName || 'Участник' }}</p>
              <span class="px-1.5 py-0.5 text-[10px] font-semibold rounded-md bg-violet-500/20 text-violet-700 dark:text-violet-300">
                Вы
              </span>
              <button
                type="button"
                @click="startEditName"
                class="p-0.5 text-slate-400 hover:text-violet-500 transition"
                title="Изменить имя"
              >
                <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15.232 5.232l3.536 3.536m-2.036-5.036a2.5 2.5 0 113.536 3.536L6.5 21.036H3v-3.572L16.732 3.732z" />
                </svg>
              </button>
            </div>

            <div class="flex items-center gap-1.5 mt-0.5">
              <span
                class="w-1.5 h-1.5 rounded-full"
                :class="webrtcStore.isLocalSpeaking ? 'bg-emerald-400 animate-pulse' : webrtcStore.isInMediaCall ? 'bg-emerald-400' : 'bg-cyan-400'"
              ></span>
              <span class="text-[11px] text-slate-500 dark:text-slate-400">
                {{ webrtcStore.isLocalSpeaking ? 'Говорит...' : webrtcStore.isInMediaCall ? 'В звонке' : 'В чате' }}
              </span>
            </div>
          </div>

          <!-- Local status icons -->
          <div class="flex items-center gap-1">
            <span
              v-if="webrtcStore.isHandRaised"
              class="w-6 h-6 rounded-lg bg-amber-500/20 text-amber-400 flex items-center justify-center text-xs"
              title="Рука поднята"
            >
              ✋
            </span>
            <span
              v-if="webrtcStore.isScreenSharing"
              class="w-6 h-6 rounded-lg bg-cyan-500/20 text-cyan-400 flex items-center justify-center"
              title="Демонстрация экрана"
            >
              <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9.75 17L9 20l-1 1h8l-1-1-.75-3M3 13h18M5 17h14a2 2 0 002-2V5a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
              </svg>
            </span>
            <template v-if="webrtcStore.isInMediaCall">
              <span
                class="w-6 h-6 rounded-lg flex items-center justify-center"
                :class="
                  webrtcStore.isAudioEnabled
                    ? 'bg-emerald-500/15 text-emerald-500 dark:text-emerald-400'
                    : 'bg-rose-500/15 text-rose-500'
                "
                :title="webrtcStore.isAudioEnabled ? 'Микрофон включён' : 'Микрофон выключен'"
              >
                <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path
                    v-if="webrtcStore.isAudioEnabled"
                    stroke-linecap="round"
                    stroke-linejoin="round"
                    stroke-width="2"
                    d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z"
                  />
                  <path
                    v-else
                    stroke-linecap="round"
                    stroke-linejoin="round"
                    stroke-width="2"
                    d="M5.586 15H4a1 1 0 01-1-1v-4a1 1 0 011-1h1.586l4.707-4.707C10.923 3.663 12 4.109 12 5v14c0 .891-1.077 1.337-1.707.707L5.586 15zM17 14l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2"
                  />
                </svg>
              </span>
            </template>
          </div>
        </div>
      </div>

      <!-- Remote Participants -->
      <div
        v-for="p in sortedParticipants"
        :key="p.id"
        class="p-2.5 rounded-2xl border transition-all"
        :class="
          isPeerSpeaking(p.id)
            ? 'bg-emerald-500/10 border-emerald-400/60 ring-1 ring-emerald-400/30'
            : 'bg-slate-100/75 dark:bg-white/5 hover:bg-slate-100 dark:hover:bg-white/10 border-slate-200/60 dark:border-white/5'
        "
      >
        <div class="flex items-center gap-3">
          <div
            class="w-9 h-9 rounded-full shrink-0 flex items-center justify-center text-xs font-bold text-white shadow-sm transition-all"
            :class="isPeerSpeaking(p.id) ? 'ring-2 ring-emerald-400 shadow-emerald-500/40' : ''"
            :style="{ backgroundColor: p.avatar_color || '#06b6d4' }"
          >
            {{ getInitials(p.display_name) }}
          </div>

          <div class="min-w-0 flex-1">
            <p class="text-sm font-medium truncate">{{ p.display_name || 'Участник' }}</p>
            <div class="flex items-center gap-1.5 mt-0.5">
              <span
                class="w-1.5 h-1.5 rounded-full"
                :class="isPeerSpeaking(p.id) ? 'bg-emerald-400 animate-pulse' : p.in_call ? 'bg-emerald-400' : 'bg-cyan-400'"
              ></span>
              <span class="text-[11px] text-slate-500 dark:text-slate-400">
                {{ isPeerSpeaking(p.id) ? 'Говорит...' : p.in_call ? 'В звонке' : 'В чате' }}
              </span>
            </div>
          </div>

          <div class="flex items-center gap-1">
            <span
              v-if="p.media_state?.handRaised"
              class="w-6 h-6 rounded-lg bg-amber-500/20 text-amber-400 flex items-center justify-center text-xs"
              title="Поднял(а) руку"
            >
              ✋
            </span>

            <!-- Per-participant volume toggle button (when peer is in call) -->
            <button
              v-if="p.in_call"
              type="button"
              @click="toggleVolumeSlider(p.id)"
              class="w-6 h-6 rounded-lg flex items-center justify-center transition"
              :class="
                getPeerVolume(p.id) === 0
                  ? 'bg-rose-500/20 text-rose-500'
                  : openVolumeForId === p.id
                    ? 'bg-violet-600 text-white'
                    : 'bg-slate-200/80 dark:bg-white/10 text-slate-600 dark:text-slate-300 hover:text-violet-500'
              "
              :title="`Громкость участника: ${getPeerVolume(p.id)}%`"
            >
              <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path
                  v-if="getPeerVolume(p.id) > 0"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  stroke-width="2"
                  d="M15.536 8.464a5 5 0 010 7.072M5.586 15H4a1 1 0 01-1-1v-4a1 1 0 011-1h1.586l4.707-4.707C10.923 3.663 12 4.109 12 5v14c0 .891-1.077 1.337-1.707.707L5.586 15z"
                />
                <path
                  v-else
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  stroke-width="2"
                  d="M5.586 15H4a1 1 0 01-1-1v-4a1 1 0 011-1h1.586l4.707-4.707C10.923 3.663 12 4.109 12 5v14c0 .891-1.077 1.337-1.707.707L5.586 15zM17 14l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2"
                />
              </svg>
            </button>

            <template v-if="p.in_call">
              <span
                class="w-6 h-6 rounded-lg flex items-center justify-center"
                :class="
                  p.media_state?.audio !== false
                    ? 'bg-emerald-500/15 text-emerald-500 dark:text-emerald-400'
                    : 'bg-rose-500/15 text-rose-500'
                "
                :title="p.media_state?.audio !== false ? 'Микрофон включён' : 'Микрофон выключен'"
              >
                <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path
                    v-if="p.media_state?.audio !== false"
                    stroke-linecap="round"
                    stroke-linejoin="round"
                    stroke-width="2"
                    d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z"
                  />
                  <path
                    v-else
                    stroke-linecap="round"
                    stroke-linejoin="round"
                    stroke-width="2"
                    d="M5.586 15H4a1 1 0 01-1-1v-4a1 1 0 011-1h1.586l4.707-4.707C10.923 3.663 12 4.109 12 5v14c0 .891-1.077 1.337-1.707.707L5.586 15zM17 14l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2"
                  />
                </svg>
              </span>
            </template>
          </div>
        </div>

        <!-- Expanded Individual Volume Slider (0% - 200%) -->
        <div
          v-if="p.in_call && openVolumeForId === p.id"
          class="mt-2.5 pt-2.5 border-t border-slate-200/70 dark:border-white/10 space-y-1.5"
        >
          <div class="flex items-center justify-between text-[11px]">
            <span class="text-slate-500 dark:text-slate-400">Громкость участника</span>
            <span class="font-mono font-semibold text-violet-600 dark:text-violet-300">
              {{ getPeerVolume(p.id) }}%
            </span>
          </div>
          <input
            type="range"
            min="0"
            max="200"
            step="5"
            :value="getPeerVolume(p.id)"
            @input="updatePeerVolume(p.id, Number($event.target.value))"
            class="w-full h-1.5 rounded-lg appearance-none cursor-pointer accent-violet-500 bg-slate-200 dark:bg-slate-700"
          />
          <div class="flex justify-between text-[10px] text-slate-400">
            <button type="button" @click="updatePeerVolume(p.id, 0)" class="hover:text-rose-400">0%</button>
            <button type="button" @click="updatePeerVolume(p.id, 100)" class="hover:text-violet-400">100%</button>
            <button type="button" @click="updatePeerVolume(p.id, 200)" class="hover:text-emerald-400">200%</button>
          </div>
        </div>
      </div>

      <!-- Empty state when alone -->
      <div
        v-if="remoteParticipants.length === 0"
        class="py-8 px-4 text-center rounded-2xl border border-dashed border-slate-300/80 dark:border-white/10"
      >
        <p class="text-xs font-medium text-slate-600 dark:text-slate-300">Пока вы здесь один</p>
        <p class="text-[11px] text-slate-500 dark:text-slate-400 mt-1">
          Отправьте код или ссылку выше, чтобы пригласить собеседников
        </p>
      </div>
    </div>
  </aside>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useGlobalStore } from '../stores/global'
import { useRoomsStore } from '../stores/rooms'
import { useWebRTCStore } from '../stores/webrtc'

const props = defineProps({
  showClose: {
    type: Boolean,
    default: true,
  },
  mode: {
    type: String,
    default: 'auto', // 'auto' | 'call' | 'chat'
  },
})

defineEmits(['close'])

const globalStore = useGlobalStore()
const roomsStore = useRoomsStore()
const webrtcStore = useWebRTCStore()

const codeCopied = ref(false)
const linkCopied = ref(false)
const isEditingName = ref(false)
const nameDraft = ref('')
const openVolumeForId = ref(null)

const activeMeta = computed(() => {
  if (props.mode === 'chat') {
    return webrtcStore.activeChatRoomMeta || webrtcStore.roomMeta || roomsStore.currentRoom
  }
  return webrtcStore.activeVoiceRoomMeta || webrtcStore.roomMeta || roomsStore.currentRoom
})

const roomCode = computed(() => activeMeta.value?.short_code || '')
const maxParticipants = computed(() => activeMeta.value?.max_participants || null)

const remoteParticipants = computed(() => {
  if (props.mode === 'chat' && Array.isArray(webrtcStore.chatParticipants)) {
    return webrtcStore.chatParticipants
  }
  return webrtcStore.participants || []
})

const totalCount = computed(() => remoteParticipants.value.length + 1)

const inviteUrl = computed(() => {
  if (roomCode.value) return `${window.location.origin}/join/${roomCode.value}`
  return window.location.href
})

const isPeerSpeaking = (peerId) => {
  const sp = webrtcStore.speakingPeers
  if (!sp) return false
  if (sp instanceof Set) return sp.has(peerId)
  return Boolean(sp[peerId])
}

const getPeerVolume = (peerId) => {
  if (typeof webrtcStore.getParticipantVolume === 'function') {
    return webrtcStore.getParticipantVolume(peerId)
  }
  return webrtcStore.participantVolumes?.[peerId] ?? 100
}

const updatePeerVolume = (peerId, val) => {
  if (typeof webrtcStore.setParticipantVolume === 'function') {
    webrtcStore.setParticipantVolume(peerId, val)
  }
}

const toggleVolumeSlider = (peerId) => {
  openVolumeForId.value = openVolumeForId.value === peerId ? null : peerId
}

const sortedParticipants = computed(() => {
  return [...remoteParticipants.value].sort((a, b) => {
    if (Boolean(a.media_state?.handRaised) !== Boolean(b.media_state?.handRaised)) {
      return a.media_state?.handRaised ? -1 : 1
    }
    if (Boolean(a.in_call) !== Boolean(b.in_call)) {
      return a.in_call ? -1 : 1
    }
    return (a.display_name || '').localeCompare(b.display_name || '', 'ru')
  })
})

const getInitials = (name) => {
  const clean = (name || 'Участник').trim()
  const parts = clean.split(/\s+/).filter(Boolean)
  if (parts.length >= 2) return (parts[0][0] + parts[1][0]).toUpperCase()
  return clean.slice(0, 2).toUpperCase() || 'У'
}

const copyText = async (text) => {
  try {
    if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(text)
      return true
    }
    const ta = document.createElement('textarea')
    ta.value = text
    ta.style.position = 'fixed'
    ta.style.opacity = '0'
    document.body.appendChild(ta)
    ta.select()
    const ok = document.execCommand('copy')
    document.body.removeChild(ta)
    return ok
  } catch {
    return false
  }
}

const copyCode = async () => {
  if (!roomCode.value) return
  if (await copyText(roomCode.value)) {
    codeCopied.value = true
    globalStore.addNotification('Код комнаты скопирован', 'success', 2000)
    setTimeout(() => (codeCopied.value = false), 2000)
  }
}

const copyLink = async () => {
  if (await copyText(inviteUrl.value)) {
    linkCopied.value = true
    globalStore.addNotification('Ссылка-приглашение скопирована', 'success', 2000)
    setTimeout(() => (linkCopied.value = false), 2000)
  }
}

const startEditName = () => {
  nameDraft.value = globalStore.displayName || ''
  isEditingName.value = true
}

const saveName = () => {
  const trimmed = nameDraft.value.trim()
  if (trimmed) {
    globalStore.setDisplayName(trimmed)
    webrtcStore.updateProfile(trimmed)
  }
  isEditingName.value = false
}
</script>
