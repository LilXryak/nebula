<template>
  <div class="nebula-bg relative h-screen w-screen overflow-hidden flex bg-slate-50 dark:bg-[#070913] text-slate-900 dark:text-white transition-colors">
    <!-- Ambient cosmic aurora -->
    <div class="pointer-events-none fixed inset-0 overflow-hidden">
      <div class="absolute -top-40 -left-32 w-[32rem] h-[32rem] rounded-full bg-violet-600/15 blur-[130px]"></div>
      <div class="absolute top-1/3 -right-40 w-[30rem] h-[30rem] rounded-full bg-cyan-500/15 blur-[130px]"></div>
    </div>

    <!-- Desktop Left Sidebar -->
    <div class="hidden lg:block h-full relative z-20">
      <WorkspaceSidebar
        :active-view="activeView"
        :active-chat-room-id="activeChatRoomId"
        @select-home="selectHome"
        @select-chat="selectChatRoom"
        @select-voice="selectVoiceRoom"
        @select-temp-room="selectTemporaryRoom"
        @create-room="openCreateModal"
        @quick-guest-room="createQuickGuestRoom"
        @join-code="handleJoinCode"
        @open-settings="showSettingsModal = true"
        @expand-voice="expandActiveVoice"
        @voice-disconnected="handleVoiceDisconnected"
        @logout="handleLogout"
      />
    </div>

    <!-- Mobile Slide-Over Sidebar Drawer -->
    <Teleport to="body">
      <div
        v-if="mobileSidebarOpen"
        class="lg:hidden fixed inset-0 z-50 flex bg-slate-950/70 backdrop-blur-sm animate-fade-in"
        @click.self="mobileSidebarOpen = false"
      >
        <WorkspaceSidebar
          :active-view="activeView"
          :active-chat-room-id="activeChatRoomId"
          :show-mobile-close="true"
          @select-home="selectHome(); mobileSidebarOpen = false"
          @select-chat="(r) => { selectChatRoom(r); mobileSidebarOpen = false }"
          @select-voice="(r) => { selectVoiceRoom(r); mobileSidebarOpen = false }"
          @select-temp-room="(r) => { selectTemporaryRoom(r); mobileSidebarOpen = false }"
          @create-room="(opts) => { openCreateModal(opts); mobileSidebarOpen = false }"
          @quick-guest-room="() => { createQuickGuestRoom(); mobileSidebarOpen = false }"
          @join-code="(c) => { handleJoinCode(c); mobileSidebarOpen = false }"
          @open-settings="() => { showSettingsModal = true; mobileSidebarOpen = false }"
          @expand-voice="() => { expandActiveVoice(); mobileSidebarOpen = false }"
          @voice-disconnected="handleVoiceDisconnected"
          @logout="handleLogout"
          @close-mobile="mobileSidebarOpen = false"
        />
      </div>
    </Teleport>

    <!-- Main Right Workspace Area -->
    <div class="relative z-10 flex-1 min-w-0 h-full flex flex-col overflow-hidden">
      <!-- Mobile Top Bar (<lg) -->
      <header class="lg:hidden h-14 px-3 py-2 flex items-center justify-between gap-2 bg-white/85 dark:bg-[#0b1020]/90 backdrop-blur-xl border-b border-slate-200/80 dark:border-white/10 shrink-0">
        <button
          type="button"
          @click="mobileSidebarOpen = true"
          class="p-2 rounded-xl bg-slate-100 dark:bg-white/5 text-slate-700 dark:text-slate-200"
          aria-label="Открыть каналы"
        >
          <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M4 12h16M4 18h16" />
          </svg>
        </button>

        <div class="min-w-0 flex-1 text-center">
          <p class="text-sm font-bold truncate">
            {{ mobileHeaderTitle }}
          </p>
        </div>

        <button
          v-if="activeView === 'chat'"
          type="button"
          @click="showChatParticipants = !showChatParticipants"
          class="p-2 rounded-xl bg-slate-100 dark:bg-white/5 text-slate-700 dark:text-slate-200"
          aria-label="Участники"
        >
          <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0z" />
          </svg>
        </button>
        <div v-else class="w-9"></div>
      </header>

      <!-- ===================================================== -->
      <!-- VIEW 1: ACTIVE TEXT CHAT CHANNEL                      -->
      <!-- ===================================================== -->
      <div
        v-if="activeView === 'chat' && activeChatRoomId"
        class="flex-1 flex min-h-0 overflow-hidden"
      >
        <div class="flex-1 min-w-0 h-full">
          <ChatPanel
            :full-mode="true"
            :show-header="true"
            :room-id="activeChatRoomId"
            :room-name="activeChatRoomName"
          >
            <template #header-actions>
              <!-- Start / Join Voice inside this chat room -->
              <button
                type="button"
                @click="startCallInCurrentChat"
                class="hidden sm:inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-semibold text-white bg-gradient-to-r from-violet-600 to-indigo-600 hover:from-violet-500 hover:to-indigo-500 shadow-sm transition"
                title="Начать видео/аудио звонок в этой комнате"
              >
                <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 10l4.553-2.276A1 1 0 0121 8.618v6.764a1 1 0 01-1.447.894L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z" />
                </svg>
                <span>Звонок</span>
              </button>

              <!-- Toggle right participants panel -->
              <button
                type="button"
                @click="showChatParticipants = !showChatParticipants"
                class="p-2 rounded-xl transition"
                :class="
                  showChatParticipants
                    ? 'bg-violet-600 text-white shadow-sm'
                    : 'bg-slate-100 dark:bg-white/5 hover:bg-slate-200 dark:hover:bg-white/10 text-slate-600 dark:text-slate-300'
                "
                title="Показать / скрыть участников"
              >
                <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0z" />
                </svg>
              </button>
            </template>
          </ChatPanel>
        </div>

        <!-- Right Participants Sidebar -->
        <div
          v-if="showChatParticipants"
          class="fixed inset-y-0 right-0 z-40 w-72 max-w-[85vw] lg:static lg:z-auto lg:w-72 shrink-0 h-full shadow-2xl lg:shadow-none"
        >
          <ParticipantsPanel
            mode="chat"
            :show-close="true"
            @close="showChatParticipants = false"
          />
        </div>
      </div>

      <!-- ===================================================== -->
      <!-- VIEW 2: EMBEDDED VOICE / VIDEO CALL STAGE             -->
      <!-- ===================================================== -->
      <div
        v-else-if="activeView === 'voice' && webrtcStore.activeVoiceRoomId"
        class="flex-1 min-h-0 overflow-hidden"
      >
        <VideoCall
          :embedded="true"
          :room-id="webrtcStore.activeVoiceRoomId"
          @leave="handleVoiceDisconnected"
        />
      </div>

      <!-- ===================================================== -->
      <!-- VIEW 3: WELCOME / OVERVIEW SCREEN                     -->
      <!-- ===================================================== -->
      <div v-else class="flex-1 overflow-y-auto p-5 sm:p-8">
        <div class="max-w-4xl mx-auto space-y-7">
          <section class="glass-card rounded-3xl p-6 sm:p-8 bg-white/80 dark:bg-slate-900/65 backdrop-blur-2xl border border-slate-200/80 dark:border-white/10 shadow-xl">
            <span class="inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs font-semibold bg-violet-500/10 text-violet-700 dark:text-violet-300 border border-violet-500/20 mb-3">
              <span class="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
              {{ globalStore.config?.site_name || 'Nebula' }} Workspace
            </span>
            <h2 class="text-2xl sm:text-3xl font-bold tracking-tight">
              Добро пожаловать, {{ globalStore.displayName || 'Участник' }}!
            </h2>
            <p class="mt-2 text-sm text-slate-600 dark:text-slate-300 max-w-2xl">
              Выберите текстовый чат или голосовой канал в левой панели, создайте временную гостевую ссылку для друзей или проверьте камеру и микрофон ниже.
            </p>
          </section>

          <section class="grid grid-cols-1 md:grid-cols-2 gap-5">
            <ActionCard
              title="Новый видеозвонок"
              description="Временная или постоянная комната видеозвонка с демонстрацией экрана, реакциями, громкостью 0–200% и гостевым входом."
              icon="video"
              accent="violet"
              badge="Видео + Чат"
              cta-label="Создать видеокомнату"
              :loading="roomsStore.isCreatingRoom && createForm.room_type === 'video'"
              @click="openCreateModal({ room_type: 'video', is_permanent: false })"
            />

            <ActionCard
              title="Новый групповой чат"
              description="Текстовый канал с отправкой картинок и файлов до 20 МБ, голосовыми сообщениями, закреплением и поиском."
              icon="chat"
              accent="cyan"
              badge="Текстовый канал"
              cta-label="Создать чат-канал"
              :loading="roomsStore.isCreatingRoom && createForm.room_type === 'chat'"
              @click="openCreateModal({ room_type: 'chat', is_permanent: true })"
            />
          </section>

          <!-- Collapsible Camera / Mic Test Card -->
          <section class="glass-card rounded-3xl overflow-hidden bg-white/80 dark:bg-slate-900/65 backdrop-blur-xl border border-slate-200/80 dark:border-white/10">
            <button
              type="button"
              @click="showMediaTest = !showMediaTest"
              class="w-full px-6 py-5 flex items-center justify-between text-left hover:bg-slate-100/50 dark:hover:bg-white/5 transition"
            >
              <div class="flex items-center gap-3">
                <div class="w-10 h-10 rounded-xl bg-cyan-500/15 text-cyan-600 dark:text-cyan-300 flex items-center justify-center">
                  <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M15 10l4.553-2.276A1 1 0 0121 8.618v6.764a1 1 0 01-1.447.894L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z" />
                  </svg>
                </div>
                <div>
                  <h3 class="text-sm font-bold">Проверка камеры и микрофона</h3>
                  <p class="text-xs text-slate-500 dark:text-slate-400">
                    {{ showMediaTest ? 'Нажмите, чтобы свернуть' : 'Протестируйте устройства перед звонком' }}
                  </p>
                </div>
              </div>

              <svg
                class="w-5 h-5 text-slate-400 transition-transform duration-200"
                :class="{ 'rotate-180': showMediaTest }"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7" />
              </svg>
            </button>

            <div v-if="showMediaTest" class="px-6 pb-6 pt-2 border-t border-slate-200/60 dark:border-white/10">
              <VideoPreview />
            </div>
          </section>
        </div>
      </div>
    </div>

    <!-- CREATE CHANNEL / ROOM MODAL -->
    <Teleport to="body">
      <div
        v-if="showCreateModal"
        class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/70 backdrop-blur-md animate-fade-in"
        @click.self="showCreateModal = false"
      >
        <div class="glass-card w-full max-w-lg rounded-3xl p-6 sm:p-7 bg-white/95 dark:bg-[#0f1424]/95 backdrop-blur-2xl border border-slate-200/80 dark:border-white/10 shadow-2xl text-slate-900 dark:text-white animate-slide-up">
          <div class="flex items-center justify-between mb-5">
            <div>
              <h3 class="text-xl font-bold tracking-tight">
                {{ createForm.is_permanent ? 'Новый постоянный канал' : 'Новая комната' }}
              </h3>
              <p class="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                Настройте формат, доступ гостей и лимит участников
              </p>
            </div>
            <button
              type="button"
              @click="showCreateModal = false"
              class="p-2 rounded-xl text-slate-400 hover:text-slate-900 dark:hover:text-white hover:bg-slate-200/70 dark:hover:bg-white/10 transition"
            >
              ✕
            </button>
          </div>

          <form @submit.prevent="submitCreateRoom" class="space-y-4">
            <!-- Room Type Switch (3 types: chat, voice, video) -->
            <div>
              <label class="block text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-2">
                Тип комнаты
              </label>
              <div class="grid grid-cols-3 gap-1.5 p-1 rounded-2xl bg-slate-100 dark:bg-slate-950/70 border border-slate-200/70 dark:border-white/10">
                <button
                  type="button"
                  @click="createForm.room_type = 'chat'"
                  class="py-2 px-2 rounded-xl text-xs font-semibold transition"
                  :class="
                    createForm.room_type === 'chat'
                      ? 'bg-gradient-to-r from-cyan-500 to-blue-600 text-white shadow'
                      : 'text-slate-600 dark:text-slate-300'
                  "
                >
                  # Чат
                </button>
                <button
                  type="button"
                  @click="createForm.room_type = 'voice'"
                  class="py-2 px-2 rounded-xl text-xs font-semibold transition"
                  :class="
                    createForm.room_type === 'voice'
                      ? 'bg-gradient-to-r from-emerald-500 to-teal-600 text-white shadow'
                      : 'text-slate-600 dark:text-slate-300'
                  "
                >
                  🔊 Голос
                </button>
                <button
                  type="button"
                  @click="createForm.room_type = 'video'"
                  class="py-2 px-2 rounded-xl text-xs font-semibold transition"
                  :class="
                    createForm.room_type === 'video'
                      ? 'bg-gradient-to-r from-violet-600 to-indigo-600 text-white shadow'
                      : 'text-slate-600 dark:text-slate-300'
                  "
                >
                  🎥 Видео
                </button>
              </div>
            </div>

            <!-- Room Name -->
            <div>
              <label class="block text-sm font-medium text-slate-700 dark:text-slate-200 mb-1.5">
                Название
              </label>
              <input
                v-model="createForm.name"
                type="text"
                maxlength="100"
                :placeholder="
                  createForm.room_type === 'chat'
                    ? 'Например: Идеи и ссылки'
                    : createForm.room_type === 'voice'
                      ? 'Например: Игровая'
                      : 'Например: Созвон с клиентом'
                "
                class="input-field w-full px-4 py-2.5 rounded-xl bg-white/90 dark:bg-slate-950/70 border border-slate-200 dark:border-white/10 focus:ring-2 focus:ring-violet-500/60 outline-none"
              />
            </div>

            <!-- Max Participants Quick Pills (up to 30 matching backend!) -->
            <div>
              <label class="block text-sm font-medium text-slate-700 dark:text-slate-200 mb-2">
                Лимит участников
              </label>
              <div class="grid grid-cols-6 gap-1.5">
                <button
                  v-for="limit in [2, 4, 8, 12, 20, 30]"
                  :key="limit"
                  type="button"
                  @click="createForm.max_participants = limit"
                  class="py-2 rounded-xl text-xs sm:text-sm font-semibold border transition"
                  :class="
                    createForm.max_participants === limit
                      ? 'bg-violet-600 text-white border-violet-500 shadow'
                      : 'bg-slate-100/80 dark:bg-white/5 border-slate-200 dark:border-white/10 text-slate-700 dark:text-slate-200 hover:border-violet-400/50'
                  "
                >
                  {{ limit }}
                </button>
              </div>
            </div>

            <!-- Permanent Channel Toggle -->
            <div class="flex items-center justify-between gap-4 p-3 rounded-2xl bg-slate-100/80 dark:bg-white/5 border border-slate-200/70 dark:border-white/10">
              <div>
                <p class="text-sm font-semibold">Постоянный канал</p>
                <p class="text-xs text-slate-500 dark:text-slate-400">
                  Не истекает со временем и закреплён в боковой панели
                </p>
              </div>
              <button
                type="button"
                role="switch"
                :aria-checked="createForm.is_permanent"
                @click="togglePermanent"
                class="relative inline-flex h-6 w-11 shrink-0 rounded-full transition-colors"
                :class="createForm.is_permanent ? 'bg-violet-600' : 'bg-slate-300 dark:bg-slate-700'"
              >
                <span
                  class="inline-block h-5 w-5 transform rounded-full bg-white shadow transition-transform mt-0.5"
                  :class="createForm.is_permanent ? 'translate-x-5' : 'translate-x-0.5'"
                />
              </button>
            </div>

            <!-- Guest Join Toggle -->
            <div class="flex items-center justify-between gap-4 p-3 rounded-2xl bg-slate-100/80 dark:bg-white/5 border border-slate-200/70 dark:border-white/10">
              <div>
                <p class="text-sm font-semibold">Гостевой вход по ссылке</p>
                <p class="text-xs text-slate-500 dark:text-slate-400">
                  Друзья и гости войдут по ссылке без пароля сервера
                </p>
              </div>
              <button
                type="button"
                role="switch"
                :aria-checked="createForm.allow_guest_join"
                @click="createForm.allow_guest_join = !createForm.allow_guest_join"
                class="relative inline-flex h-6 w-11 shrink-0 rounded-full transition-colors"
                :class="createForm.allow_guest_join ? 'bg-emerald-500' : 'bg-slate-300 dark:bg-slate-700'"
              >
                <span
                  class="inline-block h-5 w-5 transform rounded-full bg-white shadow transition-transform mt-0.5"
                  :class="createForm.allow_guest_join ? 'translate-x-5' : 'translate-x-0.5'"
                />
              </button>
            </div>

            <!-- Optional Passcode -->
            <div>
              <label class="block text-sm font-medium text-slate-700 dark:text-slate-200 mb-1.5">
                Код-пароль комнаты <span class="text-xs font-normal text-slate-400">(опционально)</span>
              </label>
              <input
                v-model="createForm.passcode"
                type="text"
                maxlength="32"
                placeholder="Оставьте пустым для входа без пароля"
                class="input-field w-full px-4 py-2.5 rounded-xl bg-white/90 dark:bg-slate-950/70 border border-slate-200 dark:border-white/10 focus:ring-2 focus:ring-violet-500/60 outline-none"
              />
            </div>

            <div class="flex gap-3 pt-2">
              <button
                type="button"
                @click="showCreateModal = false"
                class="flex-1 py-3 px-4 rounded-xl text-sm font-medium bg-slate-200/80 hover:bg-slate-200 dark:bg-white/10 dark:hover:bg-white/15 text-slate-800 dark:text-white transition"
              >
                Отмена
              </button>
              <button
                type="submit"
                :disabled="roomsStore.isCreatingRoom"
                class="flex-[1.3] py-3 px-5 rounded-xl text-sm font-semibold text-white bg-gradient-to-r from-violet-600 to-indigo-600 hover:from-violet-500 hover:to-indigo-500 shadow-lg shadow-violet-600/30 disabled:opacity-50 transition flex items-center justify-center gap-2"
              >
                <span
                  v-if="roomsStore.isCreatingRoom"
                  class="w-4 h-4 rounded-full border-2 border-white/30 border-t-white animate-spin"
                ></span>
                <span>{{ roomsStore.isCreatingRoom ? 'Создаём...' : 'Создать' }}</span>
              </button>
            </div>
          </form>
        </div>
      </div>
    </Teleport>

    <!-- PASSCODE PROMPT MODAL -->
    <Teleport to="body">
      <div
        v-if="passcodeModal.open"
        class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/70 backdrop-blur-md animate-fade-in"
        @click.self="closePasscodeModal"
      >
        <div class="glass-card w-full max-w-md rounded-3xl p-6 bg-white/95 dark:bg-[#0f1424]/95 backdrop-blur-2xl border border-slate-200/80 dark:border-white/10 shadow-2xl text-slate-900 dark:text-white animate-slide-up">
          <div class="flex items-center gap-3 mb-4">
            <div class="w-11 h-11 rounded-2xl bg-amber-500/15 text-amber-500 flex items-center justify-center">
              <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
              </svg>
            </div>
            <div>
              <h3 class="text-lg font-bold">Требуется пароль комнаты</h3>
              <p class="text-xs text-slate-500 dark:text-slate-400">
                {{ passcodeModal.roomName || `Комната ${passcodeModal.identifier}` }}
              </p>
            </div>
          </div>

          <form @submit.prevent="submitPasscodeJoin" class="space-y-4">
            <input
              v-model="passcodeModal.passcode"
              type="password"
              autofocus
              placeholder="Введите пароль комнаты"
              class="input-field w-full px-4 py-3 rounded-xl bg-white/90 dark:bg-slate-950/70 border border-slate-200 dark:border-white/10 focus:ring-2 focus:ring-violet-500/60 outline-none"
            />
            <p v-if="passcodeModal.error" class="text-xs text-rose-500">
              {{ passcodeModal.error }}
            </p>
            <div class="flex gap-3">
              <button
                type="button"
                @click="closePasscodeModal"
                class="flex-1 py-2.5 rounded-xl text-sm font-medium bg-slate-200/80 dark:bg-white/10 text-slate-800 dark:text-white transition"
              >
                Отмена
              </button>
              <button
                type="submit"
                :disabled="!passcodeModal.passcode.trim() || roomsStore.isJoiningRoom"
                class="flex-1 py-2.5 rounded-xl text-sm font-semibold text-white bg-gradient-to-r from-violet-600 to-indigo-600 hover:from-violet-500 hover:to-indigo-500 disabled:opacity-50 transition"
              >
                Войти
              </button>
            </div>
          </form>
        </div>
      </div>
    </Teleport>

    <!-- ROOM CREATED MODAL -->
    <RoomCreatedModal
      v-if="createdRoom"
      :room="createdRoom"
      @close="createdRoom = null"
    />

    <!-- SETTINGS MODAL -->
    <SettingsModal
      v-if="showSettingsModal"
      @close="showSettingsModal = false"
    />
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onBeforeUnmount } from 'vue'
import { useRouter } from 'vue-router'
import { useGlobalStore } from '../stores/global'
import { useRoomsStore } from '../stores/rooms'
import { useWebRTCStore } from '../stores/webrtc'
import WorkspaceSidebar from './WorkspaceSidebar.vue'
import ChatPanel from './ChatPanel.vue'
import ParticipantsPanel from './ParticipantsPanel.vue'
import VideoCall from './VideoCall.vue'
import ActionCard from './ActionCard.vue'
import VideoPreview from './VideoPreview.vue'
import RoomCreatedModal from './RoomCreatedModal.vue'
import SettingsModal from './SettingsModal.vue'

const router = useRouter()
const globalStore = useGlobalStore()
const roomsStore = useRoomsStore()
const webrtcStore = useWebRTCStore()

const activeView = ref('home') // 'chat' | 'voice' | 'home'
const activeChatRoomId = ref('')
const activeChatRoomName = ref('')
const mobileSidebarOpen = ref(false)
const showChatParticipants = ref(typeof window !== 'undefined' ? window.innerWidth >= 1280 : true)
const showSettingsModal = ref(false)
const showCreateModal = ref(false)
const showMediaTest = ref(false)
const createdRoom = ref(null)

const createForm = reactive({
  name: '',
  room_type: 'video',
  max_participants: 12,
  is_permanent: false,
  allow_guest_join: true,
  is_public: true,
  passcode: '',
})

const passcodeModal = reactive({
  open: false,
  identifier: '',
  roomName: '',
  passcode: '',
  error: '',
  targetAction: 'auto', // 'chat' | 'voice' | 'auto'
})

const mobileHeaderTitle = computed(() => {
  if (activeView.value === 'chat') return `# ${activeChatRoomName.value || 'Чат'}`
  if (activeView.value === 'voice') {
    return webrtcStore.activeVoiceRoomMeta?.name || 'Голосовой канал'
  }
  return globalStore.config?.site_name || 'Nebula'
})

const selectHome = () => {
  activeView.value = 'home'
}

const selectChatRoom = async (room) => {
  if (!room?.room_id) return
  if (room.has_passcode && roomsStore.currentRoom?.room_id !== room.room_id) {
    passcodeModal.identifier = room.short_code || room.room_id
    passcodeModal.roomName = room.name || `Чат ${room.short_code}`
    passcodeModal.passcode = ''
    passcodeModal.error = ''
    passcodeModal.targetAction = 'chat'
    passcodeModal.open = true
    return
  }

  activeChatRoomId.value = room.room_id
  activeChatRoomName.value = room.name || `Чат ${room.short_code}`
  activeView.value = 'chat'

  if (typeof webrtcStore.openChatRoom === 'function') {
    await webrtcStore.openChatRoom(room.room_id)
  } else {
    await webrtcStore.connectToRoom(room.room_id, { joinMedia: false })
  }
  webrtcStore.setChatOpen(true)
}

const selectVoiceRoom = async (room) => {
  if (!room?.room_id) return

  // If already in this voice channel, simply expand it
  if (webrtcStore.isInMediaCall && webrtcStore.activeVoiceRoomId === room.room_id) {
    activeView.value = 'voice'
    return
  }

  if (room.has_passcode && roomsStore.currentRoom?.room_id !== room.room_id) {
    passcodeModal.identifier = room.short_code || room.room_id
    passcodeModal.roomName = room.name || `Голос ${room.short_code}`
    passcodeModal.passcode = ''
    passcodeModal.error = ''
    passcodeModal.targetAction = 'voice'
    passcodeModal.open = true
    return
  }

  const isVideo = room.room_type === 'video'
  if (typeof webrtcStore.connectVoiceChannel === 'function') {
    await webrtcStore.connectVoiceChannel(room.room_id, {
      video: isVideo,
      audio: true,
      syncChat: !activeChatRoomId.value,
    })
  } else {
    await webrtcStore.connectToRoom(room.room_id, { joinMedia: true, video: isVideo, audio: true })
  }

  activeView.value = 'voice'
  roomsStore.fetchPublicRooms()
}

const selectTemporaryRoom = async (room) => {
  if (!room) return
  if (room.room_type === 'chat') {
    await selectChatRoom(room)
  } else {
    await selectVoiceRoom(room)
  }
}

const startCallInCurrentChat = async () => {
  if (!activeChatRoomId.value) return
  if (typeof webrtcStore.connectVoiceChannel === 'function') {
    await webrtcStore.connectVoiceChannel(activeChatRoomId.value, {
      video: true,
      audio: true,
      syncChat: true,
    })
  } else {
    await webrtcStore.joinMediaCall({ video: true, audio: true })
  }
  activeView.value = 'voice'
  roomsStore.fetchPublicRooms()
}

const expandActiveVoice = () => {
  if (webrtcStore.activeVoiceRoomId) {
    activeView.value = 'voice'
  }
}

const handleVoiceDisconnected = () => {
  if (activeView.value === 'voice') {
    if (activeChatRoomId.value) {
      activeView.value = 'chat'
    } else if (roomsStore.permanentChats?.length > 0) {
      selectChatRoom(roomsStore.permanentChats[0])
    } else {
      activeView.value = 'home'
    }
  }
  roomsStore.fetchPublicRooms()
}

const openCreateModal = (opts = {}) => {
  createForm.room_type = opts.room_type || 'video'
  createForm.is_permanent = Boolean(opts.is_permanent)
  createForm.allow_guest_join = opts.is_permanent ? false : true
  createForm.is_public = true
  createForm.name = ''
  createForm.max_participants = Number(globalStore.config?.default_max_participants) || 12
  createForm.passcode = ''
  showCreateModal.value = true
}

const togglePermanent = () => {
  createForm.is_permanent = !createForm.is_permanent
  createForm.allow_guest_join = !createForm.is_permanent
}

const submitCreateRoom = async () => {
  const payload = {
    name: createForm.name.trim(),
    room_type: createForm.room_type,
    max_participants: createForm.max_participants,
    is_permanent: createForm.is_permanent,
    allow_guest_join: createForm.allow_guest_join,
    is_public: true,
  }
  if (createForm.passcode.trim()) {
    payload.passcode = createForm.passcode.trim()
  }

  const result = await roomsStore.createRoom(payload)
  if (result?.success && result.room) {
    showCreateModal.value = false
    await roomsStore.fetchPublicRooms()
    if (payload.is_permanent) {
      if (payload.room_type === 'chat') {
        await selectChatRoom(result.room)
      } else {
        await selectVoiceRoom(result.room)
      }
    } else {
      createdRoom.value = result.room
    }
  }
}

const createQuickGuestRoom = async () => {
  const result = await roomsStore.createRoom({
    name: `Встреча ${globalStore.displayName || 'Nebula'}`,
    room_type: 'video',
    max_participants: Number(globalStore.config?.default_max_participants) || 12,
    is_permanent: false,
    allow_guest_join: true,
    is_public: true,
  })
  if (result?.success && result.room) {
    createdRoom.value = result.room
    roomsStore.fetchPublicRooms()
  }
}

const handleJoinCode = async (rawCode, passcode = '') => {
  const result = await roomsStore.joinRoom(rawCode, {
    passcode: passcode || undefined,
    display_name: globalStore.displayName || 'Участник',
  })

  if (result?.success && result.room) {
    passcodeModal.open = false
    const room = result.room
    if (passcodeModal.targetAction === 'chat' || (passcodeModal.targetAction === 'auto' && room.room_type === 'chat')) {
      await selectChatRoom(room)
    } else {
      await selectVoiceRoom(room)
    }
    return
  }

  if (result?.code === 'PASSCODE_REQUIRED') {
    passcodeModal.identifier = rawCode
    passcodeModal.error = passcode ? 'Неверный пароль комнаты' : ''
    passcodeModal.passcode = ''
    passcodeModal.open = true
    return
  }

  if (passcodeModal.open) {
    passcodeModal.error = result?.error || 'Не удалось войти в комнату'
  }
}

const submitPasscodeJoin = () => {
  if (!passcodeModal.passcode.trim()) return
  handleJoinCode(passcodeModal.identifier, passcodeModal.passcode.trim())
}

const closePasscodeModal = () => {
  passcodeModal.open = false
  passcodeModal.passcode = ''
  passcodeModal.error = ''
  passcodeModal.targetAction = 'auto'
}

const handleLogout = async () => {
  webrtcStore.disconnect()
  if (typeof roomsStore.disconnectLobby === 'function') {
    roomsStore.disconnectLobby()
  }
  await globalStore.logout()
  router.push('/login')
}

// Global Push-to-Talk Space listener inside Workspace (works even while browsing text chats!)
const isEditableTarget = (target) => {
  if (!target) return false
  const tag = target.tagName
  return tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || target.isContentEditable
}

const handleWorkspacePttDown = (e) => {
  if (!webrtcStore.isPushToTalk || !webrtcStore.isInMediaCall) return
  const key = webrtcStore.pttKey || 'Space'
  if (e.code !== key || e.repeat || isEditableTarget(e.target)) return
  e.preventDefault()
  if (typeof webrtcStore.setPttActive === 'function') {
    webrtcStore.setPttActive(true)
  }
}

const handleWorkspacePttUp = (e) => {
  if (!webrtcStore.isPushToTalk) return
  const key = webrtcStore.pttKey || 'Space'
  if (e.code !== key) return
  if (typeof webrtcStore.setPttActive === 'function') {
    webrtcStore.setPttActive(false)
  }
}

onMounted(async () => {
  window.addEventListener('keydown', handleWorkspacePttDown)
  window.addEventListener('keyup', handleWorkspacePttUp)

  await globalStore.loadConfig()
  roomsStore.loadHistory()
  await roomsStore.fetchPublicRooms()

  if (typeof roomsStore.connectLobby === 'function') {
    roomsStore.connectLobby()
  }

  // Auto-open the first permanent chat channel ("Общий чат") for an instant Discord/Telegram experience
  if (roomsStore.permanentChats && roomsStore.permanentChats.length > 0 && !activeChatRoomId.value) {
    await selectChatRoom(roomsStore.permanentChats[0])
  }
})

onBeforeUnmount(() => {
  window.removeEventListener('keydown', handleWorkspacePttDown)
  window.removeEventListener('keyup', handleWorkspacePttUp)
  if (typeof roomsStore.disconnectLobby === 'function') {
    roomsStore.disconnectLobby()
  }
})
</script>
