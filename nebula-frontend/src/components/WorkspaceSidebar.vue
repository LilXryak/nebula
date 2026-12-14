<template>
  <aside
    class="flex flex-col h-full w-72 shrink-0 bg-white/90 dark:bg-[#0b1020]/95 backdrop-blur-2xl border-r border-slate-200/80 dark:border-white/10 text-slate-900 dark:text-white select-none"
  >
    <!-- Brand Header -->
    <div class="h-14 px-3.5 flex items-center justify-between gap-2 border-b border-slate-200/80 dark:border-white/10 shrink-0">
      <button
        type="button"
        @click="$emit('select-home')"
        class="flex items-center gap-2.5 min-w-0 text-left group"
        title="Обзор Workspace"
      >
        <div class="w-8 h-8 shrink-0 rounded-xl bg-gradient-to-br from-violet-600 via-indigo-600 to-cyan-500 flex items-center justify-center shadow-md shadow-violet-600/25 group-hover:scale-105 transition">
          <svg class="w-4 h-4 text-white" viewBox="0 0 24 24" fill="none" stroke="currentColor">
            <circle cx="12" cy="12" r="3.5" stroke-width="2" />
            <ellipse cx="12" cy="12" rx="9" ry="3.8" transform="rotate(-28 12 12)" stroke-width="1.6" />
          </svg>
        </div>
        <span class="font-bold text-base tracking-tight truncate">
          {{ globalStore.config?.site_name || 'Nebula' }}
        </span>
      </button>

      <div class="flex items-center gap-1 shrink-0">
        <!-- Sound notifications toggle -->
        <button
          type="button"
          @click="toggleSound"
          class="p-1.5 rounded-lg hover:bg-slate-200/80 dark:hover:bg-white/10 transition"
          :class="globalStore.soundEnabled !== false ? 'text-slate-600 dark:text-slate-300' : 'text-rose-500'"
          :title="globalStore.soundEnabled !== false ? 'Выключить звуки уведомлений' : 'Включить звуки уведомлений'"
          aria-label="Звуки уведомлений"
        >
          <svg v-if="globalStore.soundEnabled !== false" class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M15.536 8.464a5 5 0 010 7.072m2.828-9.9a9 9 0 010 12.728M5.586 15H4a1 1 0 01-1-1v-4a1 1 0 011-1h1.586l4.707-4.707C10.923 3.663 12 4.109 12 5v14c0 .891-1.077 1.337-1.707.707L5.586 15z" />
          </svg>
          <svg v-else class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M5.586 15H4a1 1 0 01-1-1v-4a1 1 0 011-1h1.586l4.707-4.707C10.923 3.663 12 4.109 12 5v14c0 .891-1.077 1.337-1.707.707L5.586 15zM17 14l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2" />
          </svg>
        </button>

        <!-- Theme toggle -->
        <button
          type="button"
          @click="globalStore.toggleTheme()"
          class="p-1.5 rounded-lg hover:bg-slate-200/80 dark:hover:bg-white/10 text-slate-600 dark:text-slate-300 transition"
          :title="globalStore.theme === 'dark' ? 'Светлая тема' : 'Тёмная тема'"
          aria-label="Переключить тему"
        >
          <svg v-if="globalStore.theme === 'dark'" class="w-4 h-4 text-amber-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M12 3v1m0 16v1m9-9h-1M4 12H3m15.364 6.364l-.707-.707M6.343 6.343l-.707-.707m12.728 0l-.707.707M6.343 17.657l-.707.707M16 12a4 4 0 11-8 0 4 4 0 018 0z" />
          </svg>
          <svg v-else class="w-4 h-4 text-violet-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M20.354 15.354A9 9 0 018.646 3.646 9.003 9.003 0 0012 21a9.003 9.003 0 008.354-5.646z" />
          </svg>
        </button>

        <!-- Settings button -->
        <button
          type="button"
          @click="$emit('open-settings')"
          class="p-1.5 rounded-lg hover:bg-slate-200/80 dark:hover:bg-white/10 text-slate-600 dark:text-slate-300 transition"
          title="Настройки сервера"
          aria-label="Настройки сервера"
        >
          <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
          </svg>
        </button>

        <!-- Close drawer on mobile -->
        <button
          v-if="showMobileClose"
          type="button"
          @click="$emit('close-mobile')"
          class="lg:hidden p-1.5 rounded-lg hover:bg-slate-200/80 dark:hover:bg-white/10 text-slate-500 dark:text-slate-300 transition"
          aria-label="Закрыть меню"
        >
          <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>
      </div>
    </div>

    <!-- Quick Guest Link + Join by Code -->
    <div class="p-3 space-y-2 border-b border-slate-200/70 dark:border-white/10 shrink-0">
      <button
        type="button"
        :disabled="roomsStore.isCreatingRoom"
        @click="$emit('quick-guest-room')"
        class="w-full py-2.5 px-3 rounded-xl text-xs font-semibold text-white bg-gradient-to-r from-violet-600 via-indigo-600 to-cyan-500 hover:from-violet-500 hover:via-indigo-500 hover:to-cyan-400 shadow-md shadow-violet-600/25 disabled:opacity-50 transition flex items-center justify-center gap-2"
      >
        <svg class="w-4 h-4 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1" />
        </svg>
        <span>Быстрая ссылка для гостя</span>
      </button>

      <form @submit.prevent="submitCode" class="flex items-center gap-1.5">
        <input
          v-model="joinCode"
          type="text"
          placeholder="Войти по коду..."
          class="flex-1 min-w-0 px-2.5 py-1.5 text-xs rounded-xl bg-slate-100/90 dark:bg-white/5 border border-slate-200/80 dark:border-white/10 text-slate-900 dark:text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-violet-500/60"
        />
        <button
          type="submit"
          :disabled="!joinCode.trim()"
          class="px-2.5 py-1.5 rounded-xl text-xs font-semibold bg-slate-200/80 dark:bg-white/10 hover:bg-violet-600 hover:text-white text-slate-700 dark:text-slate-200 disabled:opacity-40 transition shrink-0"
          title="Войти по коду"
        >
          →
        </button>
      </form>
    </div>

    <!-- Scrollable Channel Sections -->
    <div class="flex-1 overflow-y-auto px-2.5 py-3 space-y-5">
      <!-- 1. PERMANENT TEXT CHATS -->
      <div>
        <div class="flex items-center justify-between px-2 mb-1.5">
          <span class="text-[11px] font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400">
            Текстовые чаты
          </span>
          <button
            type="button"
            @click="$emit('create-room', { room_type: 'chat', is_permanent: true })"
            class="w-5 h-5 rounded-md flex items-center justify-center text-slate-500 dark:text-slate-400 hover:text-violet-600 dark:hover:text-white hover:bg-slate-200/70 dark:hover:bg-white/10 transition"
            title="Создать постоянный чат"
          >
            <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.2" d="M12 4v16m8-8H4" />
            </svg>
          </button>
        </div>

        <div class="space-y-0.5">
          <button
            v-for="room in permanentChats"
            :key="room.room_id"
            type="button"
            @click="$emit('select-chat', room)"
            class="w-full flex items-center justify-between gap-2 px-2.5 py-2 rounded-xl text-left text-sm transition group"
            :class="
              activeView === 'chat' && activeChatRoomId === room.room_id
                ? 'bg-violet-600/15 text-violet-700 dark:text-white font-semibold border border-violet-500/30'
                : 'text-slate-700 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-white/5 border border-transparent'
            "
          >
            <div class="flex items-center gap-2 min-w-0">
              <span
                class="text-base font-bold leading-none shrink-0"
                :class="
                  activeView === 'chat' && activeChatRoomId === room.room_id
                    ? 'text-violet-500 dark:text-violet-400'
                    : 'text-slate-400 group-hover:text-slate-600 dark:group-hover:text-slate-200'
                "
              >#</span>
              <span class="truncate">{{ room.name || `Чат ${room.short_code}` }}</span>
            </div>

            <div class="flex items-center gap-1.5 shrink-0">
              <span v-if="room.has_passcode" class="text-[11px] opacity-60" title="Защищён паролем">🔒</span>
              <span
                v-if="unreadCount(room.room_id) > 0"
                class="min-w-[18px] h-[18px] px-1 rounded-full bg-rose-500 text-white text-[10px] font-bold flex items-center justify-center"
              >
                {{ unreadCount(room.room_id) > 99 ? '99+' : unreadCount(room.room_id) }}
              </span>
            </div>
          </button>

          <p v-if="permanentChats.length === 0" class="px-2.5 py-1.5 text-xs text-slate-400">
            Нет текстовых каналов
          </p>
        </div>
      </div>

      <!-- 2. PERMANENT VOICE CHANNELS -->
      <div>
        <div class="flex items-center justify-between px-2 mb-1.5">
          <span class="text-[11px] font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400">
            Голосовые каналы
          </span>
          <button
            type="button"
            @click="$emit('create-room', { room_type: 'voice', is_permanent: true })"
            class="w-5 h-5 rounded-md flex items-center justify-center text-slate-500 dark:text-slate-400 hover:text-emerald-500 dark:hover:text-white hover:bg-slate-200/70 dark:hover:bg-white/10 transition"
            title="Создать голосовой канал"
          >
            <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.2" d="M12 4v16m8-8H4" />
            </svg>
          </button>
        </div>

        <div class="space-y-1">
          <div v-for="room in permanentVoices" :key="room.room_id">
            <button
              type="button"
              @click="$emit('select-voice', room)"
              class="w-full flex items-center justify-between gap-2 px-2.5 py-2 rounded-xl text-left text-sm transition group"
              :class="
                isVoiceChannelActive(room.room_id)
                  ? 'bg-emerald-500/15 text-emerald-700 dark:text-emerald-200 font-semibold border border-emerald-500/30'
                  : 'text-slate-700 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-white/5 border border-transparent'
              "
            >
              <div class="flex items-center gap-2 min-w-0">
                <svg
                  class="w-4 h-4 shrink-0"
                  :class="isVoiceChannelActive(room.room_id) ? 'text-emerald-500' : 'text-slate-400'"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M15.536 8.464a5 5 0 010 7.072m2.828-9.9a9 9 0 010 12.728M5.586 15H4a1 1 0 01-1-1v-4a1 1 0 011-1h1.586l4.707-4.707C10.923 3.663 12 4.109 12 5v14c0 .891-1.077 1.337-1.707.707L5.586 15z" />
                </svg>
                <span class="truncate">{{ room.name || `Голос ${room.short_code}` }}</span>
              </div>

              <span class="text-[11px] font-mono text-slate-500 dark:text-slate-400 shrink-0">
                {{ getVoiceMembers(room).length }}/{{ room.max_participants || 12 }}
              </span>
            </button>

            <!-- Live participants inside this voice channel -->
            <div
              v-if="getVoiceMembers(room).length > 0"
              class="ml-5 mt-1 pl-2.5 border-l border-slate-200/80 dark:border-white/10 space-y-1"
            >
              <div
                v-for="member in getVoiceMembers(room)"
                :key="member.id"
                class="flex items-center justify-between gap-2 py-1 px-1.5 rounded-lg text-xs"
              >
                <div class="flex items-center gap-2 min-w-0">
                  <div
                    class="w-5 h-5 rounded-full shrink-0 flex items-center justify-center text-[9px] font-bold text-white transition-all"
                    :class="member.isSpeaking ? 'ring-2 ring-emerald-400 shadow-sm shadow-emerald-400/50' : ''"
                    :style="{ backgroundColor: member.avatar_color || '#7c3aed' }"
                  >
                    {{ getInitials(member.display_name) }}
                  </div>
                  <span
                    class="truncate"
                    :class="member.isSpeaking ? 'text-emerald-600 dark:text-emerald-300 font-semibold' : 'text-slate-600 dark:text-slate-300'"
                  >
                    {{ member.display_name }}
                  </span>
                </div>

                <div class="flex items-center gap-1 shrink-0">
                  <span
                    v-if="member.isSpeaking"
                    class="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse"
                    title="Говорит"
                  ></span>
                  <span
                    v-if="member.media_state?.audio === false"
                    class="text-rose-500"
                    title="Микрофон выкл."
                  >
                    <svg class="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5.586 15H4a1 1 0 01-1-1v-4a1 1 0 011-1h1.586l4.707-4.707C10.923 3.663 12 4.109 12 5v14c0 .891-1.077 1.337-1.707.707L5.586 15zM17 14l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2" />
                    </svg>
                  </span>
                </div>
              </div>
            </div>
          </div>

          <p v-if="permanentVoices.length === 0" class="px-2.5 py-1.5 text-xs text-slate-400">
            Нет голосовых каналов
          </p>
        </div>
      </div>

      <!-- 3. TEMPORARY & GUEST ROOMS -->
      <div>
        <div class="flex items-center justify-between px-2 mb-1.5">
          <span class="text-[11px] font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400">
            Временные комнаты
          </span>
          <button
            type="button"
            @click="$emit('create-room', { room_type: 'video', is_permanent: false })"
            class="w-5 h-5 rounded-md flex items-center justify-center text-slate-500 dark:text-slate-400 hover:text-cyan-500 dark:hover:text-white hover:bg-slate-200/70 dark:hover:bg-white/10 transition"
            title="Создать временную комнату"
          >
            <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.2" d="M12 4v16m8-8H4" />
            </svg>
          </button>
        </div>

        <div class="space-y-1">
          <button
            v-for="room in temporaryRoomsList"
            :key="room.room_id"
            type="button"
            @click="$emit('select-temp-room', room)"
            class="w-full flex items-center justify-between gap-2 px-2.5 py-2 rounded-xl text-left text-xs transition border border-transparent hover:bg-slate-100 dark:hover:bg-white/5"
            :class="
              (activeView === 'chat' && activeChatRoomId === room.room_id) || isVoiceChannelActive(room.room_id)
                ? 'bg-cyan-500/10 border-cyan-500/30 text-cyan-700 dark:text-cyan-200 font-semibold'
                : 'text-slate-700 dark:text-slate-300'
            "
          >
            <div class="min-w-0 flex-1">
              <div class="flex items-center gap-1.5">
                <span class="truncate font-medium">
                  {{ room.name || `Комната ${room.short_code}` }}
                </span>
                <span v-if="room.has_passcode" class="text-[10px]">🔒</span>
              </div>
              <div class="flex items-center gap-1.5 mt-0.5 text-[10px] text-slate-500 dark:text-slate-400">
                <span class="font-mono">{{ room.short_code }}</span>
                <span
                  v-if="room.allow_guest_join"
                  class="px-1.5 py-0.5 rounded bg-emerald-500/15 text-emerald-600 dark:text-emerald-300 font-medium"
                >
                  Гости
                </span>
              </div>
            </div>
            <span class="text-[11px] font-mono text-slate-400 shrink-0">
              {{ room.participant_count ?? (room.participants?.length || 0) }}/{{ room.max_participants || 12 }}
            </span>
          </button>

          <p v-if="temporaryRoomsList.length === 0" class="px-2.5 py-1.5 text-xs text-slate-400">
            Нет активных временных комнат
          </p>
        </div>
      </div>
    </div>

    <!-- Voice Mini Bar (appears whenever user is in a voice/video call) -->
    <VoiceMiniBar
      v-if="webrtcStore.isInMediaCall"
      @expand="$emit('expand-voice')"
      @disconnected="$emit('voice-disconnected')"
    />

    <!-- Bottom Profile Dock -->
    <div class="p-2.5 border-t border-slate-200/80 dark:border-white/10 bg-slate-100/80 dark:bg-slate-950/60 shrink-0">
      <div class="flex items-center justify-between gap-2">
        <div class="flex items-center gap-2 min-w-0 flex-1">
          <div
            class="w-8 h-8 rounded-full shrink-0 flex items-center justify-center text-xs font-bold text-white shadow-sm transition-all"
            :class="webrtcStore.isLocalSpeaking ? 'ring-2 ring-emerald-400 shadow-emerald-400/40' : ''"
            :style="{ backgroundColor: globalStore.avatarColor || '#7c3aed' }"
          >
            {{ getInitials(globalStore.displayName) }}
          </div>

          <div v-if="isEditingName" class="min-w-0 flex-1">
            <input
              ref="nameInputRef"
              v-model="nameDraft"
              type="text"
              maxlength="40"
              @keyup.enter="saveDisplayName"
              @keyup.esc="isEditingName = false"
              @blur="saveDisplayName"
              class="w-full px-2 py-0.5 text-xs rounded-lg bg-white dark:bg-slate-900 border border-violet-500/60 focus:outline-none"
            />
          </div>
          <button
            v-else
            type="button"
            @click="startEditName"
            class="min-w-0 flex-1 text-left group"
            title="Нажмите, чтобы изменить имя"
          >
            <p class="text-xs font-semibold truncate group-hover:text-violet-600 dark:group-hover:text-violet-300 transition">
              {{ globalStore.displayName || 'Участник' }}
            </p>
            <p class="text-[10px] text-slate-500 dark:text-slate-400 truncate">
              {{ webrtcStore.isPushToTalk ? 'Рация (Пробел)' : 'В сети' }}
            </p>
          </button>
        </div>

        <div class="flex items-center gap-1 shrink-0">
          <!-- Push-to-Talk quick toggle -->
          <button
            type="button"
            @click="togglePtt"
            class="px-2 py-1.5 rounded-lg text-[10px] font-bold transition border"
            :class="
              webrtcStore.isPushToTalk
                ? 'bg-amber-500/20 text-amber-600 dark:text-amber-300 border-amber-500/40'
                : 'bg-white/70 dark:bg-white/5 text-slate-500 dark:text-slate-400 border-slate-200/80 dark:border-white/10 hover:text-slate-900 dark:hover:text-white'
            "
            :title="webrtcStore.isPushToTalk ? 'Отключить режим рации (Push-to-Talk)' : 'Включить режим рации (Пробел)'"
          >
            PTT
          </button>

          <!-- Logout -->
          <button
            v-if="globalStore.config?.require_password"
            type="button"
            @click="$emit('logout')"
            class="p-1.5 rounded-lg text-slate-500 hover:text-rose-500 hover:bg-rose-500/10 transition"
            title="Выйти с сервера"
            aria-label="Выйти"
          >
            <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
            </svg>
          </button>
        </div>
      </div>
    </div>
  </aside>
</template>

<script setup>
import { ref, computed, nextTick } from 'vue'
import { useGlobalStore } from '../stores/global'
import { useRoomsStore } from '../stores/rooms'
import { useWebRTCStore } from '../stores/webrtc'
import VoiceMiniBar from './VoiceMiniBar.vue'

const props = defineProps({
  activeView: {
    type: String,
    default: 'chat',
  },
  activeChatRoomId: {
    type: String,
    default: '',
  },
  showMobileClose: {
    type: Boolean,
    default: false,
  },
})

const emit = defineEmits([
  'select-home',
  'select-chat',
  'select-voice',
  'select-temp-room',
  'create-room',
  'quick-guest-room',
  'join-code',
  'open-settings',
  'expand-voice',
  'voice-disconnected',
  'logout',
  'close-mobile',
])

const globalStore = useGlobalStore()
const roomsStore = useRoomsStore()
const webrtcStore = useWebRTCStore()

const joinCode = ref('')
const isEditingName = ref(false)
const nameDraft = ref('')
const nameInputRef = ref(null)

const permanentChats = computed(() => {
  if (Array.isArray(roomsStore.permanentChats)) return roomsStore.permanentChats
  return (roomsStore.publicRooms || []).filter((r) => r.is_permanent && r.room_type === 'chat')
})

const permanentVoices = computed(() => {
  if (Array.isArray(roomsStore.permanentVoices)) return roomsStore.permanentVoices
  return (roomsStore.publicRooms || []).filter((r) => r.is_permanent && r.room_type !== 'chat')
})

const temporaryRoomsList = computed(() => {
  const fromApi = Array.isArray(roomsStore.temporaryRooms)
    ? roomsStore.temporaryRooms
    : (roomsStore.publicRooms || []).filter((r) => !r.is_permanent)
  const seen = new Set(fromApi.map((r) => r.room_id))
  const recentExtra = (roomsStore.roomHistory || [])
    .filter((r) => r && r.room_id && !seen.has(r.room_id) && !r.is_permanent)
    .slice(0, 5)
  return [...fromApi, ...recentExtra]
})

const isVoiceChannelActive = (roomId) => {
  return Boolean(webrtcStore.isInMediaCall && webrtcStore.activeVoiceRoomId === roomId)
}

const unreadCount = (roomId) => {
  if (props.activeView === 'chat' && props.activeChatRoomId === roomId) return 0
  return Number(webrtcStore.unreadByRoom?.[roomId] || 0)
}

const getVoiceMembers = (room) => {
  const raw = Array.isArray(room.participants) ? room.participants : []
  const selfId = webrtcStore.localParticipantId
  const list = []
  const seen = new Set()

  // If we are connected to this exact voice room, prefer live store data for speaking state
  if (isVoiceChannelActive(room.room_id)) {
    seen.add(selfId)
    list.push({
      id: selfId || 'self',
      display_name: globalStore.displayName || 'Участник',
      avatar_color: globalStore.avatarColor || '#7c3aed',
      isSpeaking: Boolean(webrtcStore.isLocalSpeaking),
      media_state: { audio: webrtcStore.isAudioEnabled, video: webrtcStore.isVideoEnabled },
    })

    for (const p of webrtcStore.participants || []) {
      seen.add(p.id)
      list.push({
        id: p.id,
        display_name: p.display_name || 'Участник',
        avatar_color: p.avatar_color || '#06b6d4',
        isSpeaking: Boolean(webrtcStore.speakingPeers?.[p.id]),
        media_state: p.media_state || {},
      })
    }
  }

  for (const p of raw) {
    const pid = p.participant_id || p.id
    if (!pid || seen.has(pid)) continue
    seen.add(pid)
    list.push({
      id: pid,
      display_name: p.display_name || 'Участник',
      avatar_color: p.avatar_color || '#06b6d4',
      isSpeaking: pid === selfId ? Boolean(webrtcStore.isLocalSpeaking) : Boolean(webrtcStore.speakingPeers?.[pid]),
      media_state: p.media_state || {},
    })
  }

  return list
}

const getInitials = (name) => {
  const clean = (name || 'Участник').trim()
  const parts = clean.split(/\s+/).filter(Boolean)
  if (parts.length >= 2) return (parts[0][0] + parts[1][0]).toUpperCase()
  return clean.slice(0, 2).toUpperCase() || 'У'
}

const submitCode = () => {
  if (!joinCode.value.trim()) return
  emit('join-code', joinCode.value.trim())
  joinCode.value = ''
}

const startEditName = () => {
  nameDraft.value = globalStore.displayName || ''
  isEditingName.value = true
  nextTick(() => nameInputRef.value?.focus())
}

const saveDisplayName = () => {
  const trimmed = nameDraft.value.trim()
  if (trimmed) {
    globalStore.setDisplayName(trimmed)
    webrtcStore.updateProfile(trimmed)
  }
  isEditingName.value = false
}

const toggleSound = () => {
  if (typeof globalStore.toggleSound === 'function') {
    globalStore.toggleSound()
  }
}

const togglePtt = () => {
  if (typeof webrtcStore.setPushToTalk === 'function') {
    webrtcStore.setPushToTalk(!webrtcStore.isPushToTalk)
    globalStore.addNotification(
      webrtcStore.isPushToTalk
        ? 'Режим рации (PTT) включён: удерживайте Пробел для передачи'
        : 'Режим рации (PTT) выключен',
      'info',
      2800
    )
  }
}
</script>
