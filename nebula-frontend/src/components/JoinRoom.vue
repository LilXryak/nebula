<template>
  <div class="nebula-bg relative min-h-screen flex items-center justify-center p-4 sm:p-6 overflow-hidden bg-slate-50 dark:bg-[#070913] text-slate-900 dark:text-white transition-colors">
    <!-- Ambient aurora -->
    <div class="pointer-events-none fixed inset-0 overflow-hidden">
      <div class="absolute -top-40 -left-32 w-[32rem] h-[32rem] rounded-full bg-violet-600/20 blur-[130px]"></div>
      <div class="absolute -bottom-40 -right-32 w-[30rem] h-[30rem] rounded-full bg-cyan-500/20 blur-[130px]"></div>
    </div>

    <!-- Top Back & Theme Bar -->
    <div class="fixed top-4 left-4 right-4 z-20 flex items-center justify-between max-w-5xl mx-auto">
      <button
        type="button"
        @click="router.push('/')"
        class="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-white/80 dark:bg-slate-900/70 backdrop-blur-xl border border-slate-200/80 dark:border-white/10 text-xs sm:text-sm font-medium text-slate-700 dark:text-slate-200 hover:bg-white dark:hover:bg-slate-800/80 transition shadow-sm"
      >
        <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10 19l-7-7m0 0l7-7m-7 7h18" />
        </svg>
        {{ globalStore.isAuthenticated ? 'В Workspace' : 'На главную' }}
      </button>

      <button
        type="button"
        @click="globalStore.toggleTheme()"
        class="p-2.5 rounded-xl bg-white/80 dark:bg-slate-900/70 backdrop-blur-xl border border-slate-200/80 dark:border-white/10 text-slate-700 dark:text-slate-200 shadow-sm transition"
        aria-label="Переключить тему"
      >
        <svg v-if="globalStore.theme === 'dark'" class="w-5 h-5 text-amber-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M12 3v1m0 16v1m9-9h-1M4 12H3m15.364 6.364l-.707-.707M6.343 6.343l-.707-.707m12.728 0l-.707.707M6.343 17.657l-.707.707M16 12a4 4 0 11-8 0 4 4 0 018 0z" />
        </svg>
        <svg v-else class="w-5 h-5 text-violet-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M20.354 15.354A9 9 0 018.646 3.646 9.003 9.003 0 0012 21a9.003 9.003 0 008.354-5.646z" />
        </svg>
      </button>
    </div>

    <!-- Main Pre-Lobby Card -->
    <div class="relative z-10 w-full max-w-4xl mt-14">
      <!-- Loading State -->
      <div
        v-if="isLoadingInfo"
        class="glass-card rounded-3xl p-12 text-center bg-white/80 dark:bg-slate-900/70 backdrop-blur-2xl border border-slate-200/80 dark:border-white/10 shadow-2xl"
      >
        <div class="w-12 h-12 mx-auto rounded-full border-2 border-violet-500/30 border-t-violet-500 animate-spin mb-4"></div>
        <h2 class="text-lg font-semibold">Загружаем информацию о комнате...</h2>
        <p class="text-xs font-mono text-slate-500 dark:text-slate-400 mt-1">{{ roomCode }}</p>
      </div>

      <!-- Not Found / Fatal Error State -->
      <div
        v-else-if="loadError"
        class="glass-card max-w-md mx-auto rounded-3xl p-8 text-center bg-white/85 dark:bg-slate-900/75 backdrop-blur-2xl border border-slate-200/80 dark:border-white/10 shadow-2xl"
      >
        <div class="w-16 h-16 mx-auto mb-4 rounded-2xl bg-rose-500/15 text-rose-500 flex items-center justify-center">
          <svg class="w-8 h-8" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
          </svg>
        </div>
        <h2 class="text-xl font-bold mb-2">Комната недоступна</h2>
        <p class="text-sm text-slate-600 dark:text-slate-300 mb-6">{{ loadError }}</p>
        <button
          type="button"
          @click="router.push('/')"
          class="w-full py-3 rounded-xl text-sm font-semibold text-white bg-gradient-to-r from-violet-600 to-indigo-600 hover:from-violet-500 hover:to-indigo-500 transition"
        >
          Вернуться на главную
        </button>
      </div>

      <!-- Pre-Lobby Workspace -->
      <div
        v-else
        class="glass-card rounded-3xl p-6 sm:p-8 bg-white/85 dark:bg-slate-900/70 backdrop-blur-2xl border border-slate-200/80 dark:border-white/10 shadow-2xl grid grid-cols-1 lg:grid-cols-12 gap-7 items-center"
      >
        <!-- Left: Live Camera Preview -->
        <div class="lg:col-span-7">
          <VideoPreview
            :initial-video="mediaPrefs.video"
            :initial-audio="mediaPrefs.audio"
            @update:media-state="handleMediaState"
          />
        </div>

        <!-- Right: Room Info + Join Controls -->
        <div class="lg:col-span-5 flex flex-col justify-between space-y-5">
          <div>
            <!-- Guest Join Banner -->
            <div
              v-if="roomInfo?.allow_guest_join"
              class="mb-3.5 inline-flex items-center gap-2 px-3 py-1.5 rounded-xl bg-emerald-500/15 border border-emerald-500/30 text-emerald-700 dark:text-emerald-300 text-xs font-semibold"
            >
              <span class="w-2 h-2 rounded-full bg-emerald-400 shrink-0"></span>
              <span>Гостевой вход — регистрация и пароль сервера не нужны</span>
            </div>

            <!-- Badges -->
            <div class="flex items-center flex-wrap gap-2 mb-3">
              <span
                class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border"
                :class="roomTypeBadgeClass"
              >
                {{ roomTypeLabel }}
              </span>
              <span class="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-medium bg-slate-200/70 dark:bg-white/10 text-slate-700 dark:text-slate-200">
                <span class="w-1.5 h-1.5 rounded-full bg-emerald-400"></span>
                {{ roomInfo?.participant_count ?? 0 }} / {{ roomInfo?.max_participants ?? 12 }} уч.
              </span>
              <span
                v-if="roomInfo?.has_passcode"
                class="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium bg-amber-500/15 text-amber-700 dark:text-amber-300 border border-amber-500/30"
              >
                🔒 Пароль
              </span>
            </div>

            <h1 class="text-2xl font-bold tracking-tight break-words">
              {{ roomInfo?.name || `Комната ${roomCode}` }}
            </h1>
            <p class="text-xs font-mono text-slate-500 dark:text-slate-400 mt-1">
              Код комнаты: {{ roomInfo?.short_code || roomCode }}
            </p>
          </div>

          <!-- Auth required notice for non-guest permanent rooms -->
          <div
            v-if="requiresServerLogin"
            class="p-4 rounded-2xl bg-amber-500/10 border border-amber-500/30 text-xs sm:text-sm text-amber-800 dark:text-amber-200 space-y-3"
          >
            <p>Эта комната доступна только участникам сервера. Войдите с паролем сервера, чтобы присоединиться.</p>
            <button
              type="button"
              @click="goToServerLogin"
              class="w-full py-2.5 px-4 rounded-xl text-xs font-semibold bg-amber-500 hover:bg-amber-400 text-slate-950 transition"
            >
              Войти на сервер
            </button>
          </div>

          <template v-else>
            <!-- Error banner -->
            <div
              v-if="joinError"
              class="p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-xs sm:text-sm text-rose-600 dark:text-rose-300"
            >
              {{ joinError }}
            </div>

            <!-- Inputs -->
            <div class="space-y-4">
              <div>
                <label class="block text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-1.5">
                  Ваше имя в комнате
                </label>
                <input
                  v-model="displayNameInput"
                  type="text"
                  maxlength="40"
                  placeholder="Как вас подписать?"
                  class="input-field w-full px-4 py-2.5 rounded-xl bg-white/90 dark:bg-slate-950/70 border border-slate-200 dark:border-white/10 focus:ring-2 focus:ring-violet-500/60 outline-none"
                />
              </div>

              <div v-if="needsPasscode">
                <label class="block text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-1.5">
                  Пароль комнаты
                </label>
                <input
                  v-model="passcodeInput"
                  type="password"
                  placeholder="Введите пароль комнаты"
                  @keyup.enter="joinRoom(true)"
                  class="input-field w-full px-4 py-2.5 rounded-xl bg-white/90 dark:bg-slate-950/70 border border-amber-500/40 focus:ring-2 focus:ring-amber-500/60 outline-none"
                />
              </div>

              <!-- Quick pre-join switches -->
              <div class="grid grid-cols-2 gap-2">
                <button
                  type="button"
                  @click="mediaPrefs.audio = !mediaPrefs.audio"
                  class="py-2 px-3 rounded-xl text-xs font-medium border flex items-center justify-center gap-1.5 transition"
                  :class="
                    mediaPrefs.audio
                      ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-700 dark:text-emerald-300'
                      : 'bg-rose-500/10 border-rose-500/30 text-rose-600 dark:text-rose-300'
                  "
                >
                  <span>{{ mediaPrefs.audio ? 'Микрофон вкл.' : 'Микрофон выкл.' }}</span>
                </button>
                <button
                  type="button"
                  @click="mediaPrefs.video = !mediaPrefs.video"
                  class="py-2 px-3 rounded-xl text-xs font-medium border flex items-center justify-center gap-1.5 transition"
                  :class="
                    mediaPrefs.video
                      ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-700 dark:text-emerald-300'
                      : 'bg-rose-500/10 border-rose-500/30 text-rose-600 dark:text-rose-300'
                  "
                >
                  <span>{{ mediaPrefs.video ? 'Камера вкл.' : 'Камера выкл.' }}</span>
                </button>
              </div>
            </div>

            <!-- Join Action Buttons -->
            <div class="space-y-2.5 pt-1">
              <button
                type="button"
                :disabled="isJoining"
                @click="joinRoom(true)"
                class="w-full py-3.5 px-5 rounded-xl text-sm font-semibold text-white bg-gradient-to-r from-violet-600 via-indigo-600 to-cyan-500 hover:from-violet-500 hover:via-indigo-500 hover:to-cyan-400 shadow-lg shadow-violet-600/30 disabled:opacity-50 transition flex items-center justify-center gap-2"
              >
                <span
                  v-if="isJoining && joiningMode === 'call'"
                  class="w-4 h-4 rounded-full border-2 border-white/30 border-t-white animate-spin"
                ></span>
                <svg v-else class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M15 10l4.553-2.276A1 1 0 0121 8.618v6.764a1 1 0 01-1.447.894L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z" />
                </svg>
                <span>Войти в звонок</span>
              </button>

              <button
                type="button"
                :disabled="isJoining"
                @click="joinRoom(false)"
                class="w-full py-3 px-4 rounded-xl text-xs sm:text-sm font-semibold bg-slate-200/80 hover:bg-slate-200 dark:bg-white/10 dark:hover:bg-white/15 text-slate-800 dark:text-white border border-slate-300/60 dark:border-white/10 disabled:opacity-50 transition flex items-center justify-center gap-2"
              >
                <span
                  v-if="isJoining && joiningMode === 'chat'"
                  class="w-4 h-4 rounded-full border-2 border-current/30 border-t-current animate-spin"
                ></span>
                <svg v-else class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
                </svg>
                <span>Войти без камеры (только чат)</span>
              </button>
            </div>
          </template>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useGlobalStore } from '../stores/global'
import { useRoomsStore } from '../stores/rooms'
import { useWebRTCStore } from '../stores/webrtc'
import VideoPreview from './VideoPreview.vue'

const route = useRoute()
const router = useRouter()
const globalStore = useGlobalStore()
const roomsStore = useRoomsStore()
const webrtcStore = useWebRTCStore()

const roomCode = computed(() => String(route.params.code || route.params.shortCode || '').trim())

const isLoadingInfo = ref(true)
const loadError = ref('')
const roomInfo = ref(null)

const displayNameInput = ref(globalStore.displayName || 'Участник')
const passcodeInput = ref('')
const passcodeRequested = ref(false)
const joinError = ref('')
const isJoining = ref(false)
const joiningMode = ref('call')

const mediaPrefs = reactive({
  video: true,
  audio: true,
  videoDeviceId: undefined,
  audioDeviceId: undefined,
})

const needsPasscode = computed(() => Boolean(roomInfo.value?.has_passcode || passcodeRequested.value))

const requiresServerLogin = computed(() => {
  if (!roomInfo.value) return false
  if (roomInfo.value.allow_guest_join) return false
  if (globalStore.config?.require_password === false) return false
  return !globalStore.isAuthenticated
})

const roomTypeLabel = computed(() => {
  const t = roomInfo.value?.room_type
  if (t === 'chat') return 'Групповой чат'
  if (t === 'voice') return 'Голосовой канал'
  return 'Видеозвонок + чат'
})

const roomTypeBadgeClass = computed(() => {
  const t = roomInfo.value?.room_type
  if (t === 'chat') return 'bg-cyan-500/15 text-cyan-700 dark:text-cyan-300 border-cyan-500/30'
  if (t === 'voice') return 'bg-emerald-500/15 text-emerald-700 dark:text-emerald-300 border-emerald-500/30'
  return 'bg-violet-500/15 text-violet-700 dark:text-violet-300 border-violet-500/30'
})

const handleMediaState = (state) => {
  mediaPrefs.video = state.video
  mediaPrefs.audio = state.audio
  mediaPrefs.videoDeviceId = state.videoDeviceId
  mediaPrefs.audioDeviceId = state.audioDeviceId
}

const goToServerLogin = () => {
  router.push({ name: 'Login', query: { redirect: route.fullPath } })
}

const loadRoomInfo = async () => {
  if (!roomCode.value) {
    loadError.value = 'Не указан код комнаты'
    isLoadingInfo.value = false
    return
  }

  isLoadingInfo.value = true
  loadError.value = ''

  try {
    await globalStore.loadConfig()
    const res =
      typeof roomsStore.lookupRoom === 'function'
        ? await roomsStore.lookupRoom(roomCode.value)
        : await roomsStore.getRoomInfo(roomCode.value)

    if (res?.success && res.room) {
      roomInfo.value = res.room
      if (res.room.room_type === 'chat' || res.room.room_type === 'voice') {
        mediaPrefs.video = false
      }
    } else if (res && res.room_id) {
      roomInfo.value = res
    } else {
      loadError.value = res?.error || 'Комната не найдена или срок её действия истёк.'
    }
  } catch (err) {
    loadError.value = err?.message || 'Не удалось загрузить информацию о комнате.'
  } finally {
    isLoadingInfo.value = false
  }
}

const joinRoom = async (withMedia) => {
  joinError.value = ''
  const name = displayNameInput.value.trim() || 'Участник'
  globalStore.setDisplayName(name)

  if (needsPasscode.value && !passcodeInput.value.trim()) {
    joinError.value = 'Введите пароль для входа в эту комнату'
    return
  }

  isJoining.value = true
  joiningMode.value = withMedia ? 'call' : 'chat'

  try {
    const result = await roomsStore.joinRoom(roomCode.value, {
      passcode: passcodeInput.value.trim() || undefined,
      display_name: name,
    })

    if (result?.success && result.room) {
      if (mediaPrefs.videoDeviceId) {
        webrtcStore.selectedVideoInput = mediaPrefs.videoDeviceId
      }
      if (mediaPrefs.audioDeviceId) {
        webrtcStore.selectedAudioInput = mediaPrefs.audioDeviceId
      }
      const targetId = result.room.room_id
      router.push({
        name: 'VideoCall',
        params: { roomId: targetId },
        query: withMedia
          ? {
              mode: 'call',
              video: mediaPrefs.video ? '1' : '0',
              audio: mediaPrefs.audio ? '1' : '0',
            }
          : { mode: 'chat' },
      })
      return
    }

    if (result?.code === 'PASSCODE_REQUIRED') {
      passcodeRequested.value = true
      joinError.value = passcodeInput.value.trim()
        ? 'Неверный пароль комнаты'
        : 'Эта комната защищена паролем. Введите его ниже.'
      return
    }

    joinError.value = result?.error || 'Не удалось присоединиться к комнате'
  } catch (err) {
    joinError.value = err?.message || 'Ошибка при подключении к комнате'
  } finally {
    isJoining.value = false
  }
}

onMounted(() => {
  loadRoomInfo()
})
</script>
