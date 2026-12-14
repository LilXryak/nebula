<template>
  <div
    class="nebula-bg relative overflow-hidden flex flex-col bg-slate-50 dark:bg-[#070913] text-slate-900 dark:text-white select-none"
    :class="embedded ? 'h-full w-full' : 'h-screen w-screen'"
  >
    <!-- Subtle ambient aurora -->
    <div class="pointer-events-none absolute inset-0 overflow-hidden">
      <div class="absolute -top-44 -left-32 w-[30rem] h-[30rem] rounded-full bg-violet-600/15 blur-[130px]"></div>
      <div class="absolute -bottom-44 -right-32 w-[28rem] h-[28rem] rounded-full bg-cyan-500/15 blur-[130px]"></div>
    </div>

    <!-- ========================================================= -->
    <!-- MODE 1: GROUP CHAT MODE (!webrtcStore.isInMediaCall)      -->
    <!-- ========================================================= -->
    <template v-if="!webrtcStore.isInMediaCall && !embedded">
      <!-- Top Bar for Standalone Chat Mode -->
      <header class="relative z-20 shrink-0 px-4 sm:px-6 py-3 bg-white/80 dark:bg-[#0f1424]/85 backdrop-blur-2xl border-b border-slate-200/80 dark:border-white/10">
        <div class="flex items-center justify-between gap-3">
          <div class="flex items-center gap-3 min-w-0">
            <button
              type="button"
              @click="leaveRoomCompletely"
              class="p-2 rounded-xl bg-slate-100 dark:bg-white/5 hover:bg-slate-200 dark:hover:bg-white/10 text-slate-700 dark:text-slate-200 transition shrink-0"
              title="Вернуться на главную"
            >
              <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10 19l-7-7m0 0l7-7m-7 7h18" />
              </svg>
            </button>

            <div class="min-w-0">
              <div class="flex items-center gap-2">
                <h1 class="text-base sm:text-lg font-bold truncate">
                  {{ roomTitle }}
                </h1>
                <span class="hidden sm:inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-semibold bg-cyan-500/15 text-cyan-700 dark:text-cyan-300 border border-cyan-500/25 shrink-0">
                  Групповой чат
                </span>
              </div>
              <div class="flex items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
                <span class="inline-flex items-center gap-1.5">
                  <span class="w-2 h-2 rounded-full" :class="wsStatusDotClass"></span>
                  {{ wsStatusLabel }}
                </span>
                <span>·</span>
                <span>{{ webrtcStore.totalParticipantCount }} уч.</span>
                <button
                  v-if="roomCode"
                  type="button"
                  @click="copyRoomCode"
                  class="hidden sm:inline-flex items-center gap-1 font-mono px-1.5 py-0.5 rounded bg-slate-200/70 dark:bg-white/10 hover:text-violet-500 transition"
                  title="Копировать код"
                >
                  {{ roomCode }}
                </button>
              </div>
            </div>
          </div>

          <div class="flex items-center gap-2 shrink-0">
            <button
              type="button"
              :disabled="isStartingCall"
              @click="startMediaCall(true, true)"
              class="px-3.5 sm:px-4 py-2 rounded-xl text-xs sm:text-sm font-semibold text-white shadow-lg transition flex items-center gap-2 disabled:opacity-60"
              :class="
                webrtcStore.activeCallParticipants.length > 0
                  ? 'bg-gradient-to-r from-emerald-500 to-teal-500 hover:from-emerald-400 hover:to-teal-400 shadow-emerald-500/30 animate-pulse'
                  : 'bg-gradient-to-r from-violet-600 to-indigo-600 hover:from-violet-500 hover:to-indigo-500 shadow-violet-600/30'
              "
            >
              <svg class="w-4 h-4 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 10l4.553-2.276A1 1 0 0121 8.618v6.764a1 1 0 01-1.447.894L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z" />
              </svg>
              <span v-if="webrtcStore.activeCallParticipants.length > 0">
                Присоединиться к звонку ({{ webrtcStore.activeCallParticipants.length }} уч.)
              </span>
              <span v-else class="hidden sm:inline">Начать видео/аудио звонок</span>
              <span v-if="webrtcStore.activeCallParticipants.length === 0" class="sm:hidden">Звонок</span>
            </button>

            <button
              type="button"
              :disabled="isStartingCall"
              @click="startMediaCall(false, true)"
              class="hidden md:inline-flex items-center gap-1.5 px-3 py-2 rounded-xl text-xs font-semibold bg-slate-200/80 hover:bg-slate-200 dark:bg-white/10 dark:hover:bg-white/15 text-slate-800 dark:text-white transition"
              title="Войти только с микрофоном"
            >
              <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z" />
              </svg>
              Аудио
            </button>

            <button
              type="button"
              @click="openInviteModal"
              class="p-2 rounded-xl bg-slate-100 dark:bg-white/5 hover:bg-slate-200 dark:hover:bg-white/10 text-slate-700 dark:text-slate-200 transition"
              title="Пригласить участников"
            >
              <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M8.684 13.342C8.886 12.938 9 12.482 9 12c0-.482-.114-.938-.316-1.342m0 2.684a3 3 0 110-2.684m0 2.684l6.632 3.316m-6.632-6l6.632-3.316m0 0a3 3 0 105.367-2.684 3 3 0 00-5.367 2.684zm0 9.316a3 3 0 105.368 2.684 3 3 0 00-5.368-2.684z" />
              </svg>
            </button>

            <button
              type="button"
              @click="showMobileParticipants = !showMobileParticipants"
              class="lg:hidden relative p-2 rounded-xl bg-slate-100 dark:bg-white/5 hover:bg-slate-200 dark:hover:bg-white/10 text-slate-700 dark:text-slate-200 transition"
              title="Участники"
            >
              <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0z" />
              </svg>
              <span class="absolute -top-1 -right-1 px-1.5 min-w-[18px] h-[18px] rounded-full bg-violet-600 text-white text-[10px] font-bold flex items-center justify-center">
                {{ webrtcStore.totalParticipantCount }}
              </span>
            </button>

            <button
              type="button"
              @click="globalStore.toggleTheme()"
              class="hidden sm:inline-flex p-2 rounded-xl bg-slate-100 dark:bg-white/5 hover:bg-slate-200 dark:hover:bg-white/10 text-slate-700 dark:text-slate-200 transition"
              title="Сменить тему"
            >
              <svg v-if="globalStore.theme === 'dark'" class="w-5 h-5 text-amber-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M12 3v1m0 16v1m9-9h-1M4 12H3m15.364 6.364l-.707-.707M6.343 6.343l-.707-.707m12.728 0l-.707.707M6.343 17.657l-.707.707M16 12a4 4 0 11-8 0 4 4 0 018 0z" />
              </svg>
              <svg v-else class="w-5 h-5 text-violet-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M20.354 15.354A9 9 0 018.646 3.646 9.003 9.003 0 0012 21a9.003 9.003 0 008.354-5.646z" />
              </svg>
            </button>
          </div>
        </div>
      </header>

      <div
        v-if="webrtcStore.activeCallParticipants.length > 0"
        class="relative z-10 px-4 sm:px-6 py-2.5 bg-gradient-to-r from-emerald-500/15 via-cyan-500/15 to-violet-500/15 border-b border-emerald-500/25 flex items-center justify-between gap-3"
      >
        <div class="flex items-center gap-2.5 text-xs sm:text-sm font-medium text-emerald-800 dark:text-emerald-200">
          <span class="w-2.5 h-2.5 rounded-full bg-emerald-400 animate-ping"></span>
          <span>
            В комнате идёт звонок — участников в эфире: {{ webrtcStore.activeCallParticipants.length }}
          </span>
        </div>
        <button
          type="button"
          @click="startMediaCall(true, true)"
          class="px-3.5 py-1.5 rounded-lg text-xs font-semibold bg-emerald-500 hover:bg-emerald-400 text-white shadow transition shrink-0"
        >
          Подключиться
        </button>
      </div>

      <div class="relative z-10 flex-1 flex min-h-0 overflow-hidden">
        <div class="flex-1 min-w-0 h-full">
          <ChatPanel :full-mode="true" :show-header="true" :room-id="effectiveRoomId" :room-name="roomTitle" />
        </div>

        <div class="hidden lg:block w-80 shrink-0 h-full">
          <ParticipantsPanel :show-close="false" />
        </div>

        <div
          v-if="showMobileParticipants"
          class="lg:hidden fixed inset-0 z-40 flex justify-end bg-slate-950/60 backdrop-blur-sm"
          @click.self="showMobileParticipants = false"
        >
          <div class="w-80 max-w-[85vw] h-full">
            <ParticipantsPanel :show-close="true" @close="showMobileParticipants = false" />
          </div>
        </div>
      </div>
    </template>

    <!-- ========================================================= -->
    <!-- MODE 2: VIDEO / VOICE CALL STAGE                          -->
    <!-- ========================================================= -->
    <template v-else>
      <!-- Top Bar for Video Call -->
      <header class="relative z-20 shrink-0 h-14 px-3 sm:px-5 flex items-center justify-between gap-3 bg-white/80 dark:bg-[#070913]/80 backdrop-blur-xl border-b border-slate-200/70 dark:border-white/10">
        <div class="flex items-center gap-2.5 min-w-0">
          <div class="w-8 h-8 rounded-xl bg-gradient-to-br from-violet-600 to-cyan-500 flex items-center justify-center shrink-0 shadow">
            <svg class="w-4 h-4 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15.536 8.464a5 5 0 010 7.072m2.828-9.9a9 9 0 010 12.728M5.586 15H4a1 1 0 01-1-1v-4a1 1 0 011-1h1.586l4.707-4.707C10.923 3.663 12 4.109 12 5v14c0 .891-1.077 1.337-1.707.707L5.586 15z" />
            </svg>
          </div>
          <div class="min-w-0">
            <h1 class="text-sm sm:text-base font-bold truncate leading-tight">
              {{ roomTitle }}
            </h1>
            <div class="flex items-center gap-2 text-[11px] text-slate-500 dark:text-slate-400">
              <span class="inline-flex items-center gap-1">
                <span class="w-1.5 h-1.5 rounded-full" :class="wsStatusDotClass"></span>
                {{ wsStatusLabel }}
              </span>
              <span>·</span>
              <span class="font-mono">{{ formattedCallDuration }}</span>
            </div>
          </div>
        </div>

        <div class="flex items-center gap-2">
          <button
            v-if="roomCode"
            type="button"
            @click="copyRoomCode"
            class="hidden sm:inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-mono font-semibold bg-slate-200/70 dark:bg-white/10 hover:bg-violet-500/20 text-slate-800 dark:text-slate-100 border border-slate-300/60 dark:border-white/10 transition"
            title="Нажмите, чтобы скопировать код комнаты"
          >
            <span>{{ roomCode }}</span>
            <svg class="w-3.5 h-3.5 opacity-70" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
            </svg>
          </button>

          <button
            v-if="!embedded"
            type="button"
            @click="switchToChatOnly"
            class="px-3 py-1.5 rounded-xl text-xs font-semibold bg-slate-200/70 dark:bg-white/10 hover:bg-slate-200 dark:hover:bg-white/15 text-slate-800 dark:text-slate-100 transition"
            title="Выйти из видеозвонка, но остаться в чате комнаты"
          >
            В чат
          </button>

          <button
            v-if="!embedded"
            type="button"
            @click="globalStore.toggleTheme()"
            class="p-2 rounded-xl bg-slate-200/70 dark:bg-white/10 hover:bg-slate-200 dark:hover:bg-white/15 text-slate-700 dark:text-slate-200 transition"
            aria-label="Переключить тему"
          >
            <svg v-if="globalStore.theme === 'dark'" class="w-4 h-4 text-amber-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M12 3v1m0 16v1m9-9h-1M4 12H3m15.364 6.364l-.707-.707M6.343 6.343l-.707-.707m12.728 0l-.707.707M6.343 17.657l-.707.707M16 12a4 4 0 11-8 0 4 4 0 018 0z" />
            </svg>
            <svg v-else class="w-4 h-4 text-violet-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M20.354 15.354A9 9 0 018.646 3.646 9.003 9.003 0 0012 21a9.003 9.003 0 008.354-5.646z" />
            </svg>
          </button>
        </div>
      </header>

      <!-- Main Call Area + Right Side Panel -->
      <div class="relative z-10 flex-1 flex min-h-0 overflow-hidden">
        <!-- Video Stage (pb-24 sm:pb-24 keeps tiles clear of Control Dock!) -->
        <div class="relative flex-1 min-w-0 h-full flex flex-col p-3 sm:p-4 pb-24 sm:pb-24 overflow-hidden">
          <!-- PIN / SPOTLIGHT LAYOUT -->
          <div v-if="pinnedTile" class="flex-1 min-h-0 flex flex-col lg:flex-row gap-3">
            <!-- Spotlight Stage -->
            <div
              class="relative flex-1 min-h-0 rounded-2xl overflow-hidden bg-slate-900 border transition-all duration-200 shadow-2xl group"
              :class="
                pinnedTile.isSpeaking
                  ? 'border-emerald-400 ring-2 ring-emerald-400 shadow-emerald-500/30'
                  : 'border-violet-500/40'
              "
              @dblclick="togglePin(pinnedTile.key)"
            >
              <video
                :ref="(el) => bindVideoStream(el, pinnedTile)"
                autoplay
                playsinline
                :muted="pinnedTile.isLocal || isPeerGainBoosted(pinnedTile.peerId)"
                class="w-full h-full transition-opacity duration-300"
                :class="[
                  pinnedTile.isScreen ? 'object-contain bg-black' : 'object-cover',
                  pinnedTile.shouldMirror ? 'mirror' : '',
                  pinnedTile.showVideo ? 'opacity-100' : 'opacity-0',
                ]"
              />

              <div
                v-if="!pinnedTile.showVideo"
                class="absolute inset-0 flex flex-col items-center justify-center bg-gradient-to-br from-slate-900 via-[#12182e] to-slate-950"
              >
                <div
                  class="w-24 h-24 rounded-full flex items-center justify-center text-3xl font-bold text-white shadow-xl transition-all"
                  :class="pinnedTile.isSpeaking ? 'ring-4 ring-emerald-400 shadow-emerald-500/40 scale-105' : ''"
                  :style="{ backgroundColor: pinnedTile.avatarColor }"
                >
                  {{ getInitials(pinnedTile.name) }}
                </div>
                <p class="mt-3 text-base font-semibold text-white">{{ pinnedTile.name }}</p>
                <p class="text-xs text-slate-400">
                  {{ pinnedTile.isSpeaking ? 'Говорит...' : 'Камера выключена' }}
                </p>
              </div>

              <button
                type="button"
                @click="pinnedKey = null"
                class="absolute top-3 right-3 px-3 py-1.5 rounded-xl text-xs font-semibold bg-slate-950/75 hover:bg-violet-600 text-white backdrop-blur-md border border-white/15 transition flex items-center gap-1.5"
              >
                <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
                </svg>
                Открепить
              </button>

              <div class="absolute top-3 left-3 flex items-center gap-1.5">
                <span
                  v-if="pinnedTile.isScreen"
                  class="px-2.5 py-1 rounded-lg text-xs font-semibold bg-cyan-500/90 text-white shadow"
                >
                  Демонстрация экрана
                </span>
                <span
                  v-if="pinnedTile.handRaised"
                  class="px-2.5 py-1 rounded-lg text-xs font-semibold bg-amber-400 text-slate-950 shadow"
                >
                  ✋ Рука поднята
                </span>
              </div>

              <div class="absolute bottom-3 left-3 flex items-center gap-2 px-3 py-1.5 rounded-xl bg-slate-950/75 backdrop-blur-md border border-white/10 text-white text-xs font-medium">
                <span v-if="pinnedTile.isSpeaking" class="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
                <span>{{ pinnedTile.name }}</span>
                <span v-if="pinnedTile.isLocal" class="text-violet-300">(Вы)</span>
                <span
                  v-if="!pinnedTile.audioEnabled"
                  class="w-5 h-5 rounded-md bg-rose-500/85 flex items-center justify-center"
                  title="Микрофон выключен"
                >
                  <svg class="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5.586 15H4a1 1 0 01-1-1v-4a1 1 0 011-1h1.586l4.707-4.707C10.923 3.663 12 4.109 12 5v14c0 .891-1.077 1.337-1.707.707L5.586 15zM17 14l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2" />
                  </svg>
                </span>
              </div>
            </div>

            <!-- Filmstrip -->
            <div
              v-if="otherTiles.length > 0"
              class="flex lg:flex-col gap-2.5 overflow-x-auto lg:overflow-y-auto lg:w-56 shrink-0 pb-1 lg:pb-0"
            >
              <div
                v-for="tile in otherTiles"
                :key="tile.key"
                @click="togglePin(tile.key)"
                class="relative w-40 lg:w-full aspect-video shrink-0 rounded-2xl overflow-hidden bg-slate-900 border cursor-pointer transition group"
                :class="
                  tile.isSpeaking
                    ? 'border-emerald-400 ring-2 ring-emerald-400/70'
                    : 'border-white/10 hover:border-violet-400/70'
                "
              >
                <video
                  :ref="(el) => bindVideoStream(el, tile)"
                  autoplay
                  playsinline
                  :muted="tile.isLocal || isPeerGainBoosted(tile.peerId)"
                  class="w-full h-full object-cover"
                  :class="[
                    tile.shouldMirror ? 'mirror' : '',
                    tile.showVideo ? 'opacity-100' : 'opacity-0',
                  ]"
                />
                <div
                  v-if="!tile.showVideo"
                  class="absolute inset-0 flex items-center justify-center bg-gradient-to-br from-slate-900 to-slate-950"
                >
                  <div
                    class="w-11 h-11 rounded-full flex items-center justify-center text-sm font-bold text-white"
                    :class="tile.isSpeaking ? 'ring-2 ring-emerald-400' : ''"
                    :style="{ backgroundColor: tile.avatarColor }"
                  >
                    {{ getInitials(tile.name) }}
                  </div>
                </div>
                <div class="absolute bottom-1.5 left-1.5 right-1.5 flex items-center justify-between gap-1">
                  <span class="px-2 py-0.5 rounded-lg bg-slate-950/75 text-white text-[11px] font-medium truncate">
                    {{ tile.name }} {{ tile.isLocal ? '(Вы)' : '' }}
                  </span>
                </div>
              </div>
            </div>
          </div>

          <!-- ADAPTIVE GRID LAYOUT (1..12+ participants) -->
          <div
            v-else
            class="flex-1 min-h-0 grid gap-3 auto-rows-fr overflow-y-auto"
            :class="videoGridClass"
          >
            <div
              v-for="tile in videoTiles"
              :key="tile.key"
              @dblclick="togglePin(tile.key)"
              class="relative min-h-[180px] rounded-2xl overflow-hidden bg-slate-900 border transition-all duration-200 shadow-lg group"
              :class="
                tile.isSpeaking
                  ? 'border-emerald-400 ring-2 ring-emerald-400 shadow-emerald-500/30'
                  : tile.handRaised
                    ? 'border-amber-400/80 ring-2 ring-amber-400/30'
                    : 'border-slate-200/20 dark:border-white/10 hover:border-violet-400/50'
              "
            >
              <!-- Always-mounted video tag so remote audio stays active even when video is off -->
              <video
                :ref="(el) => bindVideoStream(el, tile)"
                autoplay
                playsinline
                :muted="tile.isLocal || isPeerGainBoosted(tile.peerId)"
                class="w-full h-full transition-opacity duration-300"
                :class="[
                  tile.isScreen ? 'object-contain bg-black' : 'object-cover',
                  tile.shouldMirror ? 'mirror' : '',
                  tile.showVideo ? 'opacity-100' : 'opacity-0',
                ]"
              />

              <!-- Cosmic Gradient Avatar when camera is off -->
              <div
                v-if="!tile.showVideo"
                class="absolute inset-0 flex flex-col items-center justify-center bg-gradient-to-br from-slate-900 via-[#12182e] to-slate-950 p-4"
              >
                <div class="relative">
                  <div
                    class="absolute inset-0 rounded-full blur-xl transition-opacity duration-200"
                    :class="tile.isSpeaking ? 'opacity-80 scale-110' : 'opacity-45'"
                    :style="{ backgroundColor: tile.isSpeaking ? '#34d399' : tile.avatarColor }"
                  ></div>
                  <div
                    class="relative w-20 h-20 sm:w-24 sm:h-24 rounded-full flex items-center justify-center text-2xl sm:text-3xl font-bold text-white shadow-xl border-2 transition-all duration-200"
                    :class="tile.isSpeaking ? 'border-emerald-400 scale-105' : 'border-white/15'"
                    :style="{ backgroundColor: tile.avatarColor }"
                  >
                    {{ getInitials(tile.name) }}
                  </div>
                </div>
                <p class="mt-3 text-sm font-semibold text-white/95 truncate max-w-[85%]">
                  {{ tile.name }}
                </p>
                <p v-if="tile.isSpeaking" class="text-[11px] font-medium text-emerald-400 mt-0.5">
                  Говорит...
                </p>
              </div>

              <!-- Top-left status badges -->
              <div class="absolute top-3 left-3 flex items-center gap-1.5">
                <span
                  v-if="tile.isScreen"
                  class="px-2.5 py-1 rounded-lg text-[11px] font-semibold bg-cyan-500/90 text-white shadow"
                >
                  Экран
                </span>
                <span
                  v-if="tile.handRaised"
                  class="px-2.5 py-1 rounded-lg text-[11px] font-semibold bg-amber-400 text-slate-950 shadow animate-bounce"
                >
                  ✋ Рука поднята
                </span>
              </div>

              <!-- Top-right Volume + Pin + Quality -->
              <div class="absolute top-3 right-3 flex items-center gap-1.5">
                <!-- Per-participant volume popover (remote tiles) -->
                <div v-if="!tile.isLocal" class="relative">
                  <button
                    type="button"
                    @click.stop="toggleTileVolume(tile.peerId)"
                    class="p-1.5 rounded-lg backdrop-blur-md border border-white/15 transition"
                    :class="
                      getPeerVolume(tile.peerId) === 0
                        ? 'bg-rose-500/90 text-white'
                        : openVolumePeerId === tile.peerId
                          ? 'bg-violet-600 text-white'
                          : 'bg-slate-950/70 hover:bg-violet-600 text-white opacity-0 group-hover:opacity-100 focus:opacity-100'
                    "
                    :title="`Громкость: ${getPeerVolume(tile.peerId)}%`"
                  >
                    <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path
                        v-if="getPeerVolume(tile.peerId) > 0"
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

                  <div
                    v-if="openVolumePeerId === tile.peerId"
                    @click.stop
                    class="absolute top-full right-0 mt-2 z-30 w-48 p-3 rounded-2xl bg-slate-950/95 backdrop-blur-xl border border-white/15 shadow-2xl text-white space-y-2"
                  >
                    <div class="flex items-center justify-between text-[11px]">
                      <span class="text-slate-300">Громкость</span>
                      <span class="font-mono font-bold text-violet-300">{{ getPeerVolume(tile.peerId) }}%</span>
                    </div>
                    <input
                      type="range"
                      min="0"
                      max="200"
                      step="5"
                      :value="getPeerVolume(tile.peerId)"
                      @input="setPeerVolume(tile.peerId, Number($event.target.value))"
                      class="w-full h-1.5 rounded-lg appearance-none cursor-pointer accent-violet-500 bg-slate-700"
                    />
                    <div class="flex justify-between text-[10px] text-slate-400">
                      <button type="button" @click="setPeerVolume(tile.peerId, 0)" class="hover:text-rose-400">0%</button>
                      <button type="button" @click="setPeerVolume(tile.peerId, 100)" class="hover:text-violet-300">100%</button>
                      <button type="button" @click="setPeerVolume(tile.peerId, 200)" class="hover:text-emerald-400">200%</button>
                    </div>
                  </div>
                </div>

                <button
                  type="button"
                  @click.stop="togglePin(tile.key)"
                  class="opacity-0 group-hover:opacity-100 focus:opacity-100 p-1.5 rounded-lg bg-slate-950/70 hover:bg-violet-600 text-white backdrop-blur-md border border-white/10 transition"
                  title="Закрепить на весь экран"
                >
                  <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 8V4m0 0h4M4 4l5 5m11-1V4m0 0h-4m4 0l-5 5M4 16v4m0 0h4m-4 0l5-5m11 5l-5-5m5 5v-4m0 4h-4" />
                  </svg>
                </button>

                <div
                  v-if="!tile.isLocal"
                  class="flex items-end gap-0.5 px-2 py-1.5 rounded-lg bg-slate-950/65 backdrop-blur-md border border-white/10"
                  :title="`Качество связи: ${qualityLabel(tile.quality)}`"
                >
                  <span
                    class="w-1 h-1.5 rounded-full"
                    :class="qualityLevel(tile.quality) >= 1 ? qualityColor(tile.quality) : 'bg-white/25'"
                  ></span>
                  <span
                    class="w-1 h-2.5 rounded-full"
                    :class="qualityLevel(tile.quality) >= 2 ? qualityColor(tile.quality) : 'bg-white/25'"
                  ></span>
                  <span
                    class="w-1 h-3.5 rounded-full"
                    :class="qualityLevel(tile.quality) >= 3 ? qualityColor(tile.quality) : 'bg-white/25'"
                  ></span>
                </div>
              </div>

              <!-- Bottom-left Name + Mic badge -->
              <div class="absolute bottom-3 left-3 right-3 flex items-center justify-between gap-2 pointer-events-none">
                <div class="inline-flex items-center gap-2 px-3 py-1.5 rounded-xl bg-slate-950/75 backdrop-blur-md border border-white/10 text-white text-xs font-medium max-w-[85%]">
                  <span v-if="tile.isSpeaking" class="w-2 h-2 rounded-full bg-emerald-400 animate-pulse shrink-0"></span>
                  <span class="truncate">{{ tile.name }}</span>
                  <span v-if="tile.isLocal" class="text-violet-300 shrink-0">(Вы)</span>
                  <span
                    v-if="!tile.audioEnabled"
                    class="w-5 h-5 shrink-0 rounded-md bg-rose-500/85 flex items-center justify-center"
                    title="Микрофон выключен"
                  >
                    <svg class="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5.586 15H4a1 1 0 01-1-1v-4a1 1 0 011-1h1.586l4.707-4.707C10.923 3.663 12 4.109 12 5v14c0 .891-1.077 1.337-1.707.707L5.586 15zM17 14l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2" />
                    </svg>
                  </span>
                </div>
              </div>
            </div>
          </div>

          <!-- Floating Call Reactions Overlay -->
          <div class="pointer-events-none absolute inset-x-0 bottom-24 top-4 overflow-hidden z-30">
            <div
              v-for="reaction in webrtcStore.floatingReactions"
              :key="reaction.id"
              class="absolute bottom-0 flex flex-col items-center animate-reaction-float"
              :style="{ left: `${reaction.left ?? 50}%` }"
            >
              <span class="text-4xl drop-shadow-lg">{{ reaction.emoji }}</span>
              <span
                v-if="reaction.display_name"
                class="mt-1 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-slate-950/75 text-white backdrop-blur-md whitespace-nowrap"
              >
                {{ reaction.display_name }}
              </span>
            </div>
          </div>

          <!-- Push-to-Talk Status Pill above Control Dock -->
          <div
            v-if="webrtcStore.isPushToTalk"
            class="absolute bottom-20 left-1/2 -translate-x-1/2 z-30 pointer-events-none"
          >
            <div
              class="px-3.5 py-1.5 rounded-full text-xs font-semibold backdrop-blur-xl border shadow-lg transition-all"
              :class="
                webrtcStore.isPttActive
                  ? 'bg-emerald-500/90 text-white border-emerald-300 shadow-emerald-500/40 scale-105'
                  : 'bg-slate-900/85 text-slate-200 border-white/15'
              "
            >
              {{ webrtcStore.isPttActive ? '🎙️ Передача (PTT)' : 'Рация: удерживайте Пробел, чтобы говорить' }}
            </div>
          </div>

          <!-- ======================================================= -->
          <!-- BOTTOM GLASS CONTROL DOCK (strict Tailwind v3 /90)      -->
          <!-- ======================================================= -->
          <div class="absolute bottom-4 left-1/2 -translate-x-1/2 z-30 max-w-[96vw]">
            <div class="relative flex items-center gap-1.5 sm:gap-2 px-2.5 sm:px-4 py-2.5 rounded-2xl bg-white/90 dark:bg-[#0f1424]/90 backdrop-blur-2xl border border-slate-200/80 dark:border-white/15 shadow-2xl shadow-black/30">
              <!-- MIC + Device & PTT Switcher -->
              <div class="relative flex items-center">
                <button
                  type="button"
                  @click="webrtcStore.toggleAudio()"
                  class="w-11 h-11 rounded-xl flex items-center justify-center transition"
                  :class="
                    webrtcStore.isAudioEnabled
                      ? 'bg-slate-200/80 dark:bg-white/10 hover:bg-slate-300/80 dark:hover:bg-white/15 text-slate-900 dark:text-white'
                      : 'bg-rose-500 hover:bg-rose-400 text-white shadow-lg shadow-rose-500/30'
                  "
                  :title="webrtcStore.isAudioEnabled ? 'Выключить микрофон' : 'Включить микрофон'"
                >
                  <svg v-if="webrtcStore.isAudioEnabled" class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z" />
                  </svg>
                  <svg v-else class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M5.586 15H4a1 1 0 01-1-1v-4a1 1 0 011-1h1.586l4.707-4.707C10.923 3.663 12 4.109 12 5v14c0 .891-1.077 1.337-1.707.707L5.586 15zM17 14l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2" />
                  </svg>
                </button>
                <button
                  type="button"
                  @click.stop="togglePopover('audio')"
                  class="hidden sm:flex w-5 h-11 -ml-1 rounded-r-xl items-center justify-center text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white transition"
                  title="Настройки микрофона и рации"
                >
                  <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 15l7-7 7 7" />
                  </svg>
                </button>

                <!-- Audio Devices & PTT Popover -->
                <div
                  v-if="activePopover === 'audio'"
                  @click.stop
                  class="absolute bottom-full left-0 mb-3 w-72 p-2.5 rounded-2xl bg-white dark:bg-[#0f1424] border border-slate-200 dark:border-white/15 shadow-2xl space-y-1.5"
                >
                  <div class="p-2 rounded-xl bg-slate-100/90 dark:bg-white/5 flex items-center justify-between gap-2">
                    <div>
                      <p class="text-xs font-semibold">Рация (Пробел)</p>
                      <p class="text-[10px] text-slate-500 dark:text-slate-400">Push-to-Talk режим</p>
                    </div>
                    <button
                      type="button"
                      role="switch"
                      :aria-checked="webrtcStore.isPushToTalk"
                      @click="togglePushToTalk"
                      class="relative inline-flex h-5 w-9 shrink-0 rounded-full transition-colors"
                      :class="webrtcStore.isPushToTalk ? 'bg-violet-600' : 'bg-slate-300 dark:bg-slate-700'"
                    >
                      <span
                        class="inline-block h-4 w-4 transform rounded-full bg-white shadow transition-transform mt-0.5"
                        :class="webrtcStore.isPushToTalk ? 'translate-x-4' : 'translate-x-0.5'"
                      />
                    </button>
                  </div>

                  <p class="px-2 pt-1 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                    Микрофон
                  </p>
                  <button
                    v-for="(dev, i) in webrtcStore.availableDevices?.audioInputs || []"
                    :key="dev.deviceId"
                    type="button"
                    @click="selectDevice('audio', dev.deviceId)"
                    class="w-full text-left px-2.5 py-2 rounded-xl text-xs truncate transition flex items-center justify-between gap-2"
                    :class="
                      webrtcStore.selectedAudioInput === dev.deviceId
                        ? 'bg-violet-600 text-white'
                        : 'hover:bg-slate-100 dark:hover:bg-white/10'
                    "
                  >
                    <span class="truncate">{{ dev.label || `Микрофон ${i + 1}` }}</span>
                    <span v-if="webrtcStore.selectedAudioInput === dev.deviceId">✓</span>
                  </button>
                  <p
                    v-if="(webrtcStore.availableDevices?.audioInputs || []).length === 0"
                    class="px-2.5 py-2 text-xs text-slate-400"
                  >
                    Устройства не найдены
                  </p>
                </div>
              </div>

              <!-- CAMERA + Device Switcher -->
              <div class="relative flex items-center">
                <button
                  type="button"
                  @click="webrtcStore.toggleVideo()"
                  class="w-11 h-11 rounded-xl flex items-center justify-center transition"
                  :class="
                    webrtcStore.isVideoEnabled
                      ? 'bg-slate-200/80 dark:bg-white/10 hover:bg-slate-300/80 dark:hover:bg-white/15 text-slate-900 dark:text-white'
                      : 'bg-rose-500 hover:bg-rose-400 text-white shadow-lg shadow-rose-500/30'
                  "
                  :title="webrtcStore.isVideoEnabled ? 'Выключить камеру' : 'Включить камеру'"
                >
                  <svg v-if="webrtcStore.isVideoEnabled" class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M15 10l4.553-2.276A1 1 0 0121 8.618v6.764a1 1 0 01-1.447.894L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z" />
                  </svg>
                  <svg v-else class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M15 10l4.553-2.276A1 1 0 0121 8.618v6.764a1 1 0 01-1.447.894L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2zM3 3l18 18" />
                  </svg>
                </button>
                <button
                  type="button"
                  @click.stop="togglePopover('video')"
                  class="hidden sm:flex w-5 h-11 -ml-1 rounded-r-xl items-center justify-center text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white transition"
                  title="Выбрать камеру"
                >
                  <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 15l7-7 7 7" />
                  </svg>
                </button>

                <div
                  v-if="activePopover === 'video'"
                  @click.stop
                  class="absolute bottom-full left-0 mb-3 w-64 p-2 rounded-2xl bg-white dark:bg-[#0f1424] border border-slate-200 dark:border-white/15 shadow-2xl space-y-1"
                >
                  <p class="px-2.5 py-1 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                    Камера
                  </p>
                  <button
                    v-for="(dev, i) in webrtcStore.availableDevices?.videoInputs || []"
                    :key="dev.deviceId"
                    type="button"
                    @click="selectDevice('video', dev.deviceId)"
                    class="w-full text-left px-2.5 py-2 rounded-xl text-xs truncate transition flex items-center justify-between gap-2"
                    :class="
                      webrtcStore.selectedVideoInput === dev.deviceId
                        ? 'bg-violet-600 text-white'
                        : 'hover:bg-slate-100 dark:hover:bg-white/10'
                    "
                  >
                    <span class="truncate">{{ dev.label || `Камера ${i + 1}` }}</span>
                    <span v-if="webrtcStore.selectedVideoInput === dev.deviceId">✓</span>
                  </button>
                  <p
                    v-if="(webrtcStore.availableDevices?.videoInputs || []).length === 0"
                    class="px-2.5 py-2 text-xs text-slate-400"
                  >
                    Устройства не найдены
                  </p>
                </div>
              </div>

              <!-- SCREEN SHARE -->
              <button
                type="button"
                @click="webrtcStore.toggleScreenShare()"
                class="w-11 h-11 rounded-xl flex items-center justify-center transition"
                :class="
                  webrtcStore.isScreenSharing
                    ? 'bg-cyan-500 text-white shadow-lg shadow-cyan-500/30'
                    : 'bg-slate-200/80 dark:bg-white/10 hover:bg-slate-300/80 dark:hover:bg-white/15 text-slate-900 dark:text-white'
                "
                :title="webrtcStore.isScreenSharing ? 'Остановить демонстрацию экрана' : 'Поделиться экраном'"
              >
                <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M9.75 17L9 20l-1 1h8l-1-1-.75-3M3 13h18M5 17h14a2 2 0 002-2V5a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
                </svg>
              </button>

              <!-- RAISE HAND -->
              <button
                type="button"
                @click="webrtcStore.toggleHandRaised()"
                class="w-11 h-11 rounded-xl flex items-center justify-center text-lg transition"
                :class="
                  webrtcStore.isHandRaised
                    ? 'bg-amber-400 text-slate-950 shadow-lg shadow-amber-400/30'
                    : 'bg-slate-200/80 dark:bg-white/10 hover:bg-slate-300/80 dark:hover:bg-white/15'
                "
                :title="webrtcStore.isHandRaised ? 'Опустить руку' : 'Поднять руку'"
              >
                ✋
              </button>

              <!-- REACTIONS POPOVER -->
              <div class="relative">
                <button
                  type="button"
                  @click.stop="togglePopover('reactions')"
                  class="w-11 h-11 rounded-xl flex items-center justify-center transition"
                  :class="
                    activePopover === 'reactions'
                      ? 'bg-violet-600 text-white'
                      : 'bg-slate-200/80 dark:bg-white/10 hover:bg-slate-300/80 dark:hover:bg-white/15 text-slate-900 dark:text-white'
                  "
                  title="Реакции"
                >
                  <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M14.828 14.828a4 4 0 01-5.656 0M9 10h.01M15 10h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                  </svg>
                </button>

                <div
                  v-if="activePopover === 'reactions'"
                  @click.stop
                  class="absolute bottom-full left-1/2 -translate-x-1/2 mb-3 flex items-center gap-1 p-2 rounded-2xl bg-white dark:bg-[#0f1424] border border-slate-200 dark:border-white/15 shadow-2xl"
                >
                  <button
                    v-for="emoji in CALL_REACTIONS"
                    :key="emoji"
                    type="button"
                    @click="sendReaction(emoji)"
                    class="w-9 h-9 rounded-xl hover:bg-slate-100 dark:hover:bg-white/10 hover:scale-125 transition flex items-center justify-center text-xl"
                  >
                    {{ emoji }}
                  </button>
                </div>
              </div>

              <div class="w-px h-7 bg-slate-300/70 dark:bg-white/15 mx-0.5 hidden sm:block"></div>

              <!-- CHAT TOGGLE WITH UNREAD BADGE -->
              <button
                type="button"
                @click="toggleSidePanel('chat')"
                class="relative w-11 h-11 rounded-xl flex items-center justify-center transition"
                :class="
                  sidePanel === 'chat'
                    ? 'bg-violet-600 text-white shadow-lg shadow-violet-600/30'
                    : 'bg-slate-200/80 dark:bg-white/10 hover:bg-slate-300/80 dark:hover:bg-white/15 text-slate-900 dark:text-white'
                "
                title="Чат комнаты"
              >
                <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
                </svg>
                <span
                  v-if="webrtcStore.unreadChatCount > 0 && sidePanel !== 'chat'"
                  class="absolute -top-1 -right-1 min-w-[19px] h-[19px] px-1 rounded-full bg-rose-500 text-white text-[10px] font-bold flex items-center justify-center shadow ring-2 ring-white dark:ring-[#0f1424]"
                >
                  {{ webrtcStore.unreadChatCount > 99 ? '99+' : webrtcStore.unreadChatCount }}
                </span>
              </button>

              <!-- PARTICIPANTS TOGGLE -->
              <button
                type="button"
                @click="toggleSidePanel('participants')"
                class="relative w-11 h-11 rounded-xl flex items-center justify-center transition"
                :class="
                  sidePanel === 'participants'
                    ? 'bg-violet-600 text-white shadow-lg shadow-violet-600/30'
                    : 'bg-slate-200/80 dark:bg-white/10 hover:bg-slate-300/80 dark:hover:bg-white/15 text-slate-900 dark:text-white'
                "
                title="Участники"
              >
                <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0z" />
                </svg>
                <span class="absolute -top-1 -right-1 min-w-[18px] h-[18px] px-1 rounded-full bg-slate-800 dark:bg-violet-500 text-white text-[10px] font-bold flex items-center justify-center">
                  {{ webrtcStore.totalParticipantCount }}
                </span>
              </button>

              <!-- INVITE BUTTON -->
              <button
                type="button"
                @click="openInviteModal"
                class="hidden sm:flex w-11 h-11 rounded-xl items-center justify-center bg-slate-200/80 dark:bg-white/10 hover:bg-slate-300/80 dark:hover:bg-white/15 text-slate-900 dark:text-white transition"
                title="Пригласить / Код комнаты"
              >
                <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M18 9v3m0 0v3m0-3h3m-3 0h-3m-2-5a4 4 0 11-8 0 4 4 0 018 0zM3 20a6 6 0 0112 0v1H3v-1z" />
                </svg>
              </button>

              <!-- STATS POPOVER -->
              <div class="relative hidden md:block">
                <button
                  type="button"
                  @click.stop="togglePopover('stats')"
                  class="w-11 h-11 rounded-xl flex items-center justify-center transition"
                  :class="
                    activePopover === 'stats'
                      ? 'bg-violet-600 text-white'
                      : 'bg-slate-200/80 dark:bg-white/10 hover:bg-slate-300/80 dark:hover:bg-white/15 text-slate-900 dark:text-white'
                  "
                  title="Статистика соединения"
                >
                  <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
                  </svg>
                </button>

                <div
                  v-if="activePopover === 'stats'"
                  @click.stop
                  class="absolute bottom-full right-0 mb-3 w-64 p-4 rounded-2xl bg-white dark:bg-[#0f1424] border border-slate-200 dark:border-white/15 shadow-2xl space-y-2.5 text-xs"
                >
                  <p class="font-semibold text-sm mb-1">Статистика связи</p>
                  <div class="flex justify-between">
                    <span class="text-slate-500 dark:text-slate-400">WebSocket</span>
                    <span class="font-semibold">{{ wsStatusLabel }}</span>
                  </div>
                  <div class="flex justify-between">
                    <span class="text-slate-500 dark:text-slate-400">Активных пиров</span>
                    <span class="font-mono font-semibold">{{ webrtcStore.connectionStats?.peersCount ?? webrtcStore.activeCallParticipants.length }}</span>
                  </div>
                  <div class="flex justify-between">
                    <span class="text-slate-500 dark:text-slate-400">Задержка (RTT)</span>
                    <span class="font-mono font-semibold">{{ webrtcStore.connectionStats?.rtt ? `${webrtcStore.connectionStats.rtt} мс` : '—' }}</span>
                  </div>
                  <div class="flex justify-between">
                    <span class="text-slate-500 dark:text-slate-400">Битрейт</span>
                    <span class="font-mono font-semibold">{{ webrtcStore.connectionStats?.bitrate ? `${webrtcStore.connectionStats.bitrate} кбит/с` : '—' }}</span>
                  </div>
                  <div class="flex justify-between">
                    <span class="text-slate-500 dark:text-slate-400">Частота кадров</span>
                    <span class="font-mono font-semibold">{{ webrtcStore.connectionStats?.fps ? `${webrtcStore.connectionStats.fps} FPS` : '—' }}</span>
                  </div>
                </div>
              </div>

              <!-- HANGUP / LEAVE CALL -->
              <button
                type="button"
                @click="leaveRoomCompletely"
                class="px-3.5 sm:px-4 h-11 rounded-xl bg-rose-500 hover:bg-rose-600 text-white font-semibold text-xs sm:text-sm shadow-lg shadow-rose-500/30 transition flex items-center gap-1.5"
                :title="embedded ? 'Отключиться от голосового канала' : 'Завершить и выйти из комнаты'"
              >
                <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M16 8l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2M5 3a2 2 0 00-2 2v1c0 8.284 6.716 15 15 15h1a2 2 0 002-2v-3.28a1 1 0 00-.684-.948l-4.493-1.498a1 1 0 00-1.21.502l-1.13 2.257a11.042 11.042 0 01-5.516-5.517l2.257-1.128a1 1 0 00.502-1.21L9.228 3.683A1 1 0 008.279 3H5z" />
                </svg>
                <span class="hidden sm:inline">{{ embedded ? 'Отключиться' : 'Выйти' }}</span>
              </button>
            </div>
          </div>
        </div>

        <!-- Right Side Panel (Chat / Participants) -->
        <div
          v-if="sidePanel"
          class="fixed inset-0 z-40 md:static md:inset-auto md:z-auto md:w-[360px] shrink-0 h-full"
        >
          <ChatPanel
            v-if="sidePanel === 'chat'"
            :full-mode="false"
            :room-id="effectiveRoomId"
            @close="closeSidePanel"
          />
          <ParticipantsPanel
            v-else-if="sidePanel === 'participants'"
            :show-close="true"
            mode="call"
            @close="closeSidePanel"
          />
        </div>
      </div>
    </template>

    <!-- INVITE MODAL -->
    <Teleport to="body">
      <div
        v-if="showInviteModal"
        class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/70 backdrop-blur-md animate-fade-in"
        @click.self="showInviteModal = false"
      >
        <div class="glass-card w-full max-w-md rounded-3xl p-6 bg-white/95 dark:bg-[#0f1424]/95 backdrop-blur-2xl border border-slate-200/80 dark:border-white/10 shadow-2xl text-slate-900 dark:text-white animate-slide-up">
          <div class="flex items-center justify-between mb-4">
            <h3 class="text-lg font-bold">Пригласить в комнату</h3>
            <button
              type="button"
              @click="showInviteModal = false"
              class="p-1.5 rounded-xl text-slate-400 hover:text-slate-900 dark:hover:text-white hover:bg-slate-200/70 dark:hover:bg-white/10 transition"
            >
              ✕
            </button>
          </div>

          <div v-if="roomCode" class="mb-4">
            <label class="block text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-1.5">
              Код комнаты
            </label>
            <div class="flex gap-2">
              <div class="flex-1 px-4 py-2.5 rounded-xl bg-slate-100 dark:bg-slate-950/70 border border-slate-200 dark:border-white/10 font-mono text-xl font-bold tracking-[0.25em] text-center text-violet-600 dark:text-violet-300">
                {{ roomCode }}
              </div>
              <button
                type="button"
                @click="copyRoomCode"
                class="px-4 py-2.5 rounded-xl text-xs font-semibold bg-slate-200/80 dark:bg-white/10 hover:bg-violet-600 hover:text-white transition"
              >
                Копировать
              </button>
            </div>
          </div>

          <div class="mb-5">
            <label class="block text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-1.5">
              Ссылка-приглашение
            </label>
            <div class="flex gap-2">
              <input
                :value="inviteUrl"
                readonly
                class="flex-1 px-3 py-2.5 rounded-xl bg-slate-100 dark:bg-slate-950/70 border border-slate-200 dark:border-white/10 text-xs font-mono truncate focus:outline-none"
              />
              <button
                type="button"
                @click="copyInviteLink"
                class="px-4 py-2.5 rounded-xl text-xs font-semibold bg-violet-600 hover:bg-violet-500 text-white transition"
              >
                Копировать
              </button>
            </div>
          </div>

          <div v-if="inviteQrUrl" class="flex flex-col items-center">
            <div class="p-3 bg-white rounded-2xl shadow border border-slate-200">
              <img :src="inviteQrUrl" alt="QR-код комнаты" class="w-36 h-36 block" />
            </div>
          </div>
        </div>
      </div>
    </Teleport>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import QRCode from 'qrcode'
import { useGlobalStore } from '../stores/global'
import { useRoomsStore } from '../stores/rooms'
import { useWebRTCStore } from '../stores/webrtc'
import ChatPanel from './ChatPanel.vue'
import ParticipantsPanel from './ParticipantsPanel.vue'

const props = defineProps({
  embedded: {
    type: Boolean,
    default: false,
  },
  roomId: {
    type: String,
    default: '',
  },
})

const emit = defineEmits(['leave'])

const route = useRoute()
const router = useRouter()
const globalStore = useGlobalStore()
const roomsStore = useRoomsStore()
const webrtcStore = useWebRTCStore()

const CALL_REACTIONS = ['❤️', '👍', '😂', '🔥', '👏', '🎉', '😮', '🚀']

const effectiveRoomId = computed(() =>
  String(props.roomId || route.params.roomId || webrtcStore.activeVoiceRoomId || '')
)

const sidePanel = ref(null) // null | 'chat' | 'participants'
const activePopover = ref(null) // null | 'audio' | 'video' | 'reactions' | 'stats'
const openVolumePeerId = ref(null)
const pinnedKey = ref(null)
const showMobileParticipants = ref(false)
const showInviteModal = ref(false)
const inviteQrUrl = ref('')
const isStartingCall = ref(false)

// Call duration timer
const callSeconds = ref(0)
let durationTimer = null

// Per-peer audio element & Web Audio GainNode boost map (for >100% volume up to 200%)
const peerVideoEls = new Map()
const peerGainNodes = new Map()
let sharedGainAudioCtx = null

const roomTitle = computed(() => {
  return (
    webrtcStore.activeVoiceRoomMeta?.name ||
    webrtcStore.roomMeta?.name ||
    roomsStore.currentRoom?.name ||
    (roomCode.value ? `Комната ${roomCode.value}` : 'Комната Nebula')
  )
})

const roomCode = computed(() => {
  return (
    webrtcStore.activeVoiceRoomMeta?.short_code ||
    webrtcStore.roomMeta?.short_code ||
    roomsStore.currentRoom?.short_code ||
    ''
  )
})

const inviteUrl = computed(() => {
  if (roomCode.value) return `${window.location.origin}/join/${roomCode.value}`
  return window.location.href
})

const wsStatusLabel = computed(() => {
  switch (webrtcStore.wsStatus) {
    case 'connected':
      return 'В сети'
    case 'connecting':
      return 'Подключение...'
    case 'reconnecting':
      return 'Переподключение...'
    default:
      return 'Отключено'
  }
})

const wsStatusDotClass = computed(() => {
  switch (webrtcStore.wsStatus) {
    case 'connected':
      return 'bg-emerald-400'
    case 'connecting':
    case 'reconnecting':
      return 'bg-amber-400 animate-pulse'
    default:
      return 'bg-rose-500'
  }
})

const formattedCallDuration = computed(() => {
  const total = callSeconds.value
  const hrs = Math.floor(total / 3600)
  const mins = Math.floor((total % 3600) / 60)
  const secs = total % 60
  const mm = String(mins).padStart(2, '0')
  const ss = String(secs).padStart(2, '0')
  return hrs > 0 ? `${String(hrs).padStart(2, '0')}:${mm}:${ss}` : `${mm}:${ss}`
})

const getPeerVolume = (peerId) => {
  if (!peerId) return 100
  if (typeof webrtcStore.getParticipantVolume === 'function') {
    return webrtcStore.getParticipantVolume(peerId)
  }
  return webrtcStore.participantVolumes?.[peerId] ?? 100
}

const isPeerGainBoosted = (peerId) => Boolean(peerId && getPeerVolume(peerId) > 100)

const cleanupPeerGain = (peerId) => {
  const entry = peerGainNodes.get(peerId)
  if (!entry) return
  try {
    entry.source.disconnect()
    entry.gain.disconnect()
  } catch {
    // ignore
  }
  peerGainNodes.delete(peerId)
}

const applyPeerVolume = (peerId, stream) => {
  if (!peerId) return
  const vol = getPeerVolume(peerId)
  const el = peerVideoEls.get(peerId)

  if (vol <= 100) {
    cleanupPeerGain(peerId)
    if (el) {
      el.muted = false
      el.volume = Math.max(0, Math.min(1, vol / 100))
    }
    return
  }

  // Boost >100% using Web Audio GainNode (mute native <video> to avoid double audio)
  if (el) {
    el.muted = true
  }
  if (!stream || !stream.getAudioTracks || stream.getAudioTracks().length === 0) return

  const AudioCtx = window.AudioContext || window.webkitAudioContext
  if (!AudioCtx) return

  try {
    if (!sharedGainAudioCtx) {
      sharedGainAudioCtx = new AudioCtx()
    }
    if (sharedGainAudioCtx.state === 'suspended') {
      sharedGainAudioCtx.resume().catch(() => {})
    }

    let entry = peerGainNodes.get(peerId)
    if (!entry || entry.stream !== stream) {
      cleanupPeerGain(peerId)
      const source = sharedGainAudioCtx.createMediaStreamSource(stream)
      const gain = sharedGainAudioCtx.createGain()
      source.connect(gain)
      gain.connect(sharedGainAudioCtx.destination)
      entry = { source, gain, stream }
      peerGainNodes.set(peerId, entry)
    }
    entry.gain.gain.value = Math.max(0, Math.min(2, vol / 100))
  } catch {
    // Fallback to max native volume if Web Audio fails
    if (el) {
      el.muted = false
      el.volume = 1
    }
  }
}

const setPeerVolume = (peerId, val) => {
  if (typeof webrtcStore.setParticipantVolume === 'function') {
    webrtcStore.setParticipantVolume(peerId, val)
  }
  const peer = (webrtcStore.participants || []).find((p) => p.id === peerId)
  applyPeerVolume(peerId, peer?.stream || null)
}

const toggleTileVolume = (peerId) => {
  openVolumePeerId.value = openVolumePeerId.value === peerId ? null : peerId
}

const isPeerSpeaking = (peerId) => {
  const sp = webrtcStore.speakingPeers
  if (!sp) return false
  if (sp instanceof Set) return sp.has(peerId)
  return Boolean(sp[peerId])
}

// Unified tiles list for local + remote participants currently in the media call
const videoTiles = computed(() => {
  const tiles = []

  const localStream = webrtcStore.isScreenSharing
    ? webrtcStore.screenStream || webrtcStore.localStream
    : webrtcStore.localStream

  const localHasActiveVideo = webrtcStore.isScreenSharing
    ? Boolean(webrtcStore.screenStream)
    : Boolean(webrtcStore.isVideoEnabled && webrtcStore.hasLocalVideo)

  tiles.push({
    key: 'local',
    peerId: null,
    isLocal: true,
    name: globalStore.displayName || 'Участник',
    avatarColor: globalStore.avatarColor || '#7c3aed',
    stream: localStream,
    showVideo: localHasActiveVideo,
    shouldMirror: !webrtcStore.isScreenSharing,
    isScreen: Boolean(webrtcStore.isScreenSharing),
    audioEnabled: Boolean(webrtcStore.isAudioEnabled),
    handRaised: Boolean(webrtcStore.isHandRaised),
    isSpeaking: Boolean(webrtcStore.isLocalSpeaking),
    quality: 100,
  })

  const remotes = webrtcStore.activeCallParticipants || []
  for (const p of remotes) {
    const hasVideoTrack = Boolean(
      p.stream && p.stream.getVideoTracks && p.stream.getVideoTracks().some((t) => t.readyState === 'live')
    )
    const videoActive = Boolean((p.media_state?.video || p.media_state?.screen) && hasVideoTrack)

    tiles.push({
      key: `peer-${p.id}`,
      peerId: p.id,
      isLocal: false,
      name: p.display_name || 'Участник',
      avatarColor: p.avatar_color || '#06b6d4',
      stream: p.stream || null,
      showVideo: videoActive,
      shouldMirror: false,
      isScreen: Boolean(p.media_state?.screen),
      audioEnabled: p.media_state?.audio !== false,
      handRaised: Boolean(p.media_state?.handRaised),
      isSpeaking: isPeerSpeaking(p.id),
      quality: p.quality ?? p.connectionState ?? 100,
    })
  }

  return tiles
})

const pinnedTile = computed(() => {
  if (!pinnedKey.value) return null
  return videoTiles.value.find((t) => t.key === pinnedKey.value) || null
})

const otherTiles = computed(() => {
  if (!pinnedKey.value) return []
  return videoTiles.value.filter((t) => t.key !== pinnedKey.value)
})

const videoGridClass = computed(() => {
  const count = videoTiles.value.length
  if (count <= 1) return 'grid-cols-1 max-w-4xl w-full mx-auto'
  if (count === 2) return 'grid-cols-1 md:grid-cols-2'
  if (count <= 4) return 'grid-cols-1 sm:grid-cols-2'
  if (count <= 6) return 'grid-cols-2 lg:grid-cols-3'
  if (count <= 9) return 'grid-cols-2 md:grid-cols-3'
  return 'grid-cols-2 md:grid-cols-3 xl:grid-cols-4'
})

// Reactively attach MediaStream to <video> and apply per-peer volume
const bindVideoStream = (el, tile) => {
  if (!el || !tile) return
  if (el.srcObject !== (tile.stream || null)) {
    el.srcObject = tile.stream || null
  }
  if (!tile.isLocal && tile.peerId) {
    peerVideoEls.set(tile.peerId, el)
    applyPeerVolume(tile.peerId, tile.stream)
  }
}

const getInitials = (name) => {
  const clean = (name || 'Участник').trim()
  const parts = clean.split(/\s+/).filter(Boolean)
  if (parts.length >= 2) return (parts[0][0] + parts[1][0]).toUpperCase()
  return clean.slice(0, 2).toUpperCase() || 'У'
}

const qualityLevel = (q) => {
  if (typeof q === 'number') {
    if (q >= 75) return 3
    if (q >= 45) return 2
    return 1
  }
  if (q === 'excellent' || q === 'good' || q === 'connected') return 3
  if (q === 'fair' || q === 'medium' || q === 'connecting') return 2
  return 1
}

const qualityColor = (q) => {
  const lvl = qualityLevel(q)
  if (lvl === 3) return 'bg-emerald-400'
  if (lvl === 2) return 'bg-amber-400'
  return 'bg-rose-500'
}

const qualityLabel = (q) => {
  const lvl = qualityLevel(q)
  if (lvl === 3) return 'Отличное'
  if (lvl === 2) return 'Среднее'
  return 'Слабое'
}

const togglePin = (key) => {
  pinnedKey.value = pinnedKey.value === key ? null : key
}

const toggleSidePanel = async (panel) => {
  if (sidePanel.value === panel) {
    sidePanel.value = null
    webrtcStore.setChatOpen(false)
  } else {
    if (
      panel === 'chat' &&
      effectiveRoomId.value &&
      webrtcStore.activeChatRoomId !== effectiveRoomId.value &&
      typeof webrtcStore.openChatRoom === 'function'
    ) {
      await webrtcStore.openChatRoom(effectiveRoomId.value)
    }
    sidePanel.value = panel
    webrtcStore.setChatOpen(panel === 'chat')
  }
}

const closeSidePanel = () => {
  sidePanel.value = null
  webrtcStore.setChatOpen(false)
}

const togglePopover = async (name) => {
  if (activePopover.value === name) {
    activePopover.value = null
    return
  }
  activePopover.value = name
  if (name === 'audio' || name === 'video') {
    await webrtcStore.enumerateDevices()
  }
}

const togglePushToTalk = () => {
  if (typeof webrtcStore.setPushToTalk === 'function') {
    webrtcStore.setPushToTalk(!webrtcStore.isPushToTalk)
  }
}

const selectDevice = async (kind, deviceId) => {
  await webrtcStore.switchDevice(kind, deviceId)
  activePopover.value = null
}

const sendReaction = (emoji) => {
  webrtcStore.sendCallReaction(emoji)
  activePopover.value = null
}

const startMediaCall = async (video = true, audio = true) => {
  if (isStartingCall.value) return
  isStartingCall.value = true
  try {
    await webrtcStore.joinMediaCall({ video, audio })
    webrtcStore.setChatOpen(false)
    sidePanel.value = null
  } finally {
    isStartingCall.value = false
  }
}

const switchToChatOnly = () => {
  pinnedKey.value = null
  sidePanel.value = null
  webrtcStore.leaveMediaCall()
  webrtcStore.setChatOpen(true)
}

const leaveRoomCompletely = async () => {
  if (props.embedded) {
    if (typeof webrtcStore.leaveVoiceChannel === 'function') {
      webrtcStore.leaveVoiceChannel()
    } else {
      webrtcStore.leaveMediaCall()
    }
    emit('leave')
    return
  }

  const id = effectiveRoomId.value
  webrtcStore.disconnect()
  if (id) {
    try {
      await roomsStore.leaveRoom(id)
    } catch {
      // ignore leave error on exit
    }
  }
  router.push('/')
}

const writeClipboard = async (text) => {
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

const copyRoomCode = async () => {
  if (!roomCode.value) return
  if (await writeClipboard(roomCode.value)) {
    globalStore.addNotification('Код комнаты скопирован', 'success', 2000)
  }
}

const copyInviteLink = async () => {
  if (await writeClipboard(inviteUrl.value)) {
    globalStore.addNotification('Ссылка-приглашение скопирована', 'success', 2000)
  }
}

const openInviteModal = async () => {
  showInviteModal.value = true
  try {
    inviteQrUrl.value = await QRCode.toDataURL(inviteUrl.value, {
      width: 240,
      margin: 1,
      color: { dark: '#0f1424', light: '#ffffff' },
    })
  } catch {
    inviteQrUrl.value = ''
  }
}

const closePopovers = () => {
  activePopover.value = null
  openVolumePeerId.value = null
}

// Push-to-Talk keyboard handlers (only when not focused in text inputs)
const isEditableTarget = (target) => {
  if (!target) return false
  const tag = target.tagName
  return tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || target.isContentEditable
}

const handlePttKeyDown = (e) => {
  if (!webrtcStore.isPushToTalk || !webrtcStore.isInMediaCall) return
  const key = webrtcStore.pttKey || 'Space'
  if (e.code !== key || e.repeat || isEditableTarget(e.target)) return
  e.preventDefault()
  if (typeof webrtcStore.setPttActive === 'function') {
    webrtcStore.setPttActive(true)
  }
}

const handlePttKeyUp = (e) => {
  if (!webrtcStore.isPushToTalk) return
  const key = webrtcStore.pttKey || 'Space'
  if (e.code !== key) return
  if (typeof webrtcStore.setPttActive === 'function') {
    webrtcStore.setPttActive(false)
  }
}

// Re-apply peer volumes when changed from ParticipantsPanel
watch(
  () => webrtcStore.participantVolumes,
  () => {
    for (const p of webrtcStore.participants || []) {
      applyPeerVolume(p.id, p.stream)
    }
  },
  { deep: true }
)

// Auto-pin when someone starts screen sharing
watch(
  () => videoTiles.value.find((t) => t.isScreen)?.key,
  (screenKey) => {
    if (screenKey) {
      pinnedKey.value = screenKey
    }
  }
)

// Manage call duration timer
watch(
  () => webrtcStore.isInMediaCall,
  (inCall) => {
    if (inCall) {
      callSeconds.value = 0
      clearInterval(durationTimer)
      durationTimer = setInterval(() => {
        callSeconds.value += 1
      }, 1000)
    } else {
      clearInterval(durationTimer)
      durationTimer = null
      if (!props.embedded) {
        webrtcStore.setChatOpen(true)
      }
    }
  },
  { immediate: true }
)

onMounted(async () => {
  window.addEventListener('click', closePopovers)
  if (!props.embedded) {
    window.addEventListener('keydown', handlePttKeyDown)
    window.addEventListener('keyup', handlePttKeyUp)
  }

  // In embedded workspace mode, Dashboard handles connecting the voice channel
  if (props.embedded) {
    if (effectiveRoomId.value && (!webrtcStore.isInMediaCall || webrtcStore.activeVoiceRoomId !== effectiveRoomId.value)) {
      if (typeof webrtcStore.connectVoiceChannel === 'function') {
        await webrtcStore.connectVoiceChannel(effectiveRoomId.value, { video: false, audio: true, syncChat: true })
      }
    }
    return
  }

  if (!effectiveRoomId.value) {
    router.replace('/')
    return
  }

  let info = roomsStore.currentRoom
  if (!info || info.room_id !== effectiveRoomId.value) {
    try {
      const res = await roomsStore.getRoomInfo(effectiveRoomId.value)
      if (res?.success && res.room) info = res.room
      else if (res?.room_id) info = res
    } catch {
      // connectToRoom will still pull room_state over WebSocket
    }
  }

  const queryMode = String(route.query.mode || '')
  const shouldJoinMedia =
    queryMode === 'chat'
      ? false
      : queryMode === 'call'
        ? true
        : info?.room_type !== 'chat'

  const wantVideo = route.query.video !== '0'
  const wantAudio = route.query.audio !== '0'

  await webrtcStore.connectToRoom(effectiveRoomId.value, {
    joinMedia: shouldJoinMedia,
    video: wantVideo,
    audio: wantAudio,
  })

  if (!webrtcStore.isInMediaCall) {
    webrtcStore.setChatOpen(true)
  }
})

onBeforeUnmount(() => {
  window.removeEventListener('click', closePopovers)
  window.removeEventListener('keydown', handlePttKeyDown)
  window.removeEventListener('keyup', handlePttKeyUp)
  clearInterval(durationTimer)

  for (const peerId of Array.from(peerGainNodes.keys())) {
    cleanupPeerGain(peerId)
  }
  peerVideoEls.clear()
  if (sharedGainAudioCtx) {
    sharedGainAudioCtx.close().catch(() => {})
    sharedGainAudioCtx = null
  }

  // Only disconnect on unmount in standalone route mode (keep voice live when switching chats in Workspace!)
  if (!props.embedded) {
    webrtcStore.disconnect()
  }
})
</script>

<style scoped>
@keyframes reactionFloat {
  0% {
    opacity: 0;
    transform: translateY(12px) scale(0.7);
  }
  15% {
    opacity: 1;
    transform: translateY(-20px) scale(1.1);
  }
  80% {
    opacity: 0.95;
    transform: translateY(-220px) scale(1);
  }
  100% {
    opacity: 0;
    transform: translateY(-300px) scale(0.9);
  }
}

.animate-reaction-float {
  animation: reactionFloat 2.6s cubic-bezier(0.22, 1, 0.36, 1) forwards;
}
</style>
