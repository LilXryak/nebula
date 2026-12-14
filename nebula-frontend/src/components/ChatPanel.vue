<template>
  <section
    class="relative flex flex-col h-full overflow-hidden text-slate-900 dark:text-white"
    :class="
      fullMode
        ? 'bg-transparent'
        : 'glass-panel bg-white/90 dark:bg-[#0f1424]/95 backdrop-blur-2xl border-l border-slate-200/80 dark:border-white/10'
    "
    @dragenter.prevent="handleDragEnter"
    @dragover.prevent="isDragOver = true"
    @dragleave.prevent="handleDragLeave"
    @drop.prevent="handleDrop"
  >
    <!-- Drag-and-drop overlay -->
    <div
      v-if="isDragOver"
      class="pointer-events-none absolute inset-2 z-40 rounded-3xl border-2 border-dashed border-violet-500 bg-violet-600/15 backdrop-blur-md flex flex-col items-center justify-center text-center p-6"
    >
      <div class="w-16 h-16 rounded-2xl bg-violet-600 text-white flex items-center justify-center shadow-xl mb-3">
        <svg class="w-8 h-8" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
        </svg>
      </div>
      <p class="text-base font-bold text-violet-700 dark:text-violet-200">Отпустите файл, чтобы отправить в чат</p>
      <p class="text-xs text-slate-600 dark:text-slate-300 mt-1">Картинки и файлы до {{ maxUploadMb }} МБ</p>
    </div>

    <!-- Header -->
    <div
      v-if="showHeader"
      class="flex items-center justify-between gap-2 px-4 py-3 border-b border-slate-200/80 dark:border-white/10 shrink-0 bg-white/75 dark:bg-[#0f1424]/80 backdrop-blur-xl"
    >
      <div class="flex items-center gap-2.5 min-w-0">
        <div class="w-8 h-8 rounded-xl bg-cyan-500/15 text-cyan-600 dark:text-cyan-300 flex items-center justify-center shrink-0">
          <span v-if="fullMode" class="text-lg font-bold leading-none">#</span>
          <svg v-else class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
          </svg>
        </div>
        <div class="min-w-0">
          <h3 class="text-sm sm:text-base font-bold leading-tight truncate">
            {{ displayRoomName }}
          </h3>
          <p class="text-[11px] text-slate-500 dark:text-slate-400">
            {{ webrtcStore.messages.length }} сообщ.
          </p>
        </div>
      </div>

      <div class="flex items-center gap-1.5 shrink-0">
        <!-- Pinned Messages Drawer Toggle -->
        <button
          v-if="pinnedList.length > 0"
          type="button"
          @click="showPinnedDrawer = !showPinnedDrawer"
          class="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-xl text-xs font-semibold transition"
          :class="
            showPinnedDrawer
              ? 'bg-amber-500/20 text-amber-600 dark:text-amber-300 border border-amber-500/30'
              : 'bg-slate-100 dark:bg-white/5 hover:bg-slate-200 dark:hover:bg-white/10 text-slate-600 dark:text-slate-300'
          "
          title="Закреплённые сообщения"
        >
          <span>📌</span>
          <span>{{ pinnedList.length }}</span>
        </button>

        <!-- Search Toggle -->
        <button
          type="button"
          @click="toggleSearch"
          class="p-2 rounded-xl transition"
          :class="
            showSearch
              ? 'bg-violet-600 text-white shadow-sm'
              : 'bg-slate-100 dark:bg-white/5 hover:bg-slate-200 dark:hover:bg-white/10 text-slate-600 dark:text-slate-300'
          "
          title="Поиск по чату"
          aria-label="Поиск по чату"
        >
          <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
          </svg>
        </button>

        <slot name="header-actions" />

        <!-- Close button in side-panel mode -->
        <button
          v-if="!fullMode"
          type="button"
          @click="$emit('close')"
          class="p-1.5 rounded-lg text-slate-500 hover:text-slate-900 dark:text-slate-400 dark:hover:text-white hover:bg-slate-200/70 dark:hover:bg-white/10 transition"
          aria-label="Закрыть чат"
        >
          <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>
      </div>
    </div>

    <!-- Search Bar & Results -->
    <div
      v-if="showSearch"
      class="px-4 py-2.5 border-b border-slate-200/80 dark:border-white/10 bg-slate-100/80 dark:bg-slate-950/60 shrink-0 space-y-2"
    >
      <div class="flex items-center gap-2" :class="fullMode ? 'max-w-4xl mx-auto' : ''">
        <div class="relative flex-1">
          <input
            ref="searchInputRef"
            v-model="searchQuery"
            type="text"
            placeholder="Поиск по сообщениям и файлам..."
            @input="handleSearchInput"
            @keyup.esc="toggleSearch"
            class="w-full pl-9 pr-8 py-2 text-xs sm:text-sm rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-white/15 focus:outline-none focus:ring-2 focus:ring-violet-500/60"
          />
          <svg class="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
          </svg>
          <button
            v-if="searchQuery"
            type="button"
            @click="clearSearch"
            class="absolute right-2.5 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-700 dark:hover:text-white"
          >
            ✕
          </button>
        </div>
        <span v-if="searchQuery.trim()" class="text-xs text-slate-500 dark:text-slate-400 shrink-0">
          {{ isSearching ? 'Ищем...' : `Найдено: ${searchResults.length}` }}
        </span>
      </div>

      <!-- Clickable search results dropdown -->
      <div
        v-if="searchQuery.trim() && !isSearching && searchResults.length > 0"
        class="max-h-40 overflow-y-auto space-y-1 pt-1"
        :class="fullMode ? 'max-w-4xl mx-auto' : ''"
      >
        <button
          v-for="res in searchResults"
          :key="res.id"
          type="button"
          @click="scrollToMessage(res.id)"
          class="w-full text-left px-3 py-1.5 rounded-xl bg-white/80 dark:bg-white/5 hover:bg-violet-500/15 border border-slate-200/70 dark:border-white/10 text-xs transition flex items-center justify-between gap-2"
        >
          <div class="min-w-0">
            <span class="font-semibold text-violet-600 dark:text-violet-300 mr-1.5">{{ res.sender_name }}:</span>
            <span class="text-slate-700 dark:text-slate-200 truncate">
              {{ res.text || res.attachment?.name || 'Вложение' }}
            </span>
          </div>
          <span class="text-[10px] text-slate-400 shrink-0">{{ formatMessageTime(res.created_at) }}</span>
        </button>
      </div>
    </div>

    <!-- Latest Pinned Message Banner -->
    <div
      v-if="latestPinned && !showPinnedDrawer"
      class="px-4 py-2 border-b border-amber-500/20 bg-amber-500/10 flex items-center justify-between gap-2 text-xs shrink-0"
    >
      <button
        type="button"
        @click="scrollToMessage(latestPinned.id)"
        class="flex items-center gap-2 min-w-0 flex-1 text-left hover:opacity-85 transition"
      >
        <span class="shrink-0">📌</span>
        <div class="min-w-0">
          <span class="font-semibold text-amber-700 dark:text-amber-300 mr-1.5">
            {{ latestPinned.sender_name }}:
          </span>
          <span class="text-slate-700 dark:text-slate-200 truncate">
            {{ latestPinned.text || latestPinned.attachment?.name || 'Вложение' }}
          </span>
        </div>
      </button>
      <button
        type="button"
        @click="showPinnedDrawer = true"
        class="px-2 py-0.5 rounded-lg text-[11px] font-semibold bg-amber-500/20 text-amber-700 dark:text-amber-300 hover:bg-amber-500/30 transition shrink-0"
      >
        Все ({{ pinnedList.length }})
      </button>
    </div>

    <!-- Expanded Pinned Messages Drawer -->
    <div
      v-if="showPinnedDrawer && pinnedList.length > 0"
      class="px-4 py-3 border-b border-amber-500/25 bg-amber-500/10 max-h-48 overflow-y-auto space-y-2 shrink-0"
    >
      <div class="flex items-center justify-between text-xs font-semibold text-amber-700 dark:text-amber-300">
        <span>📌 Закреплённые сообщения ({{ pinnedList.length }})</span>
        <button type="button" @click="showPinnedDrawer = false" class="hover:underline">Скрыть</button>
      </div>
      <div
        v-for="pin in pinnedList"
        :key="pin.id"
        class="flex items-center justify-between gap-2 p-2 rounded-xl bg-white/80 dark:bg-slate-900/80 border border-amber-500/20 text-xs"
      >
        <button
          type="button"
          @click="scrollToMessage(pin.id); showPinnedDrawer = false"
          class="min-w-0 flex-1 text-left"
        >
          <p class="font-semibold text-slate-900 dark:text-white truncate">{{ pin.sender_name }}</p>
          <p class="text-slate-600 dark:text-slate-300 truncate">
            {{ pin.text || pin.attachment?.name || 'Вложение' }}
          </p>
        </button>
        <button
          type="button"
          @click="handleTogglePin(pin.id)"
          class="px-2 py-1 rounded-lg text-[11px] text-rose-500 hover:bg-rose-500/10 transition shrink-0"
          title="Открепить"
        >
          Открепить
        </button>
      </div>
    </div>

    <!-- Messages Scroll Area -->
    <div
      ref="scrollContainer"
      @scroll="handleScroll"
      class="relative flex-1 overflow-y-auto px-3 sm:px-5 py-4 space-y-1.5"
    >
      <div :class="fullMode ? 'max-w-4xl mx-auto space-y-1.5' : 'space-y-1.5'">
        <!-- Empty state -->
        <div
          v-if="webrtcStore.messages.length === 0"
          class="flex flex-col items-center justify-center py-16 text-center"
        >
          <div class="w-16 h-16 rounded-2xl bg-gradient-to-br from-violet-600/20 to-cyan-500/20 border border-violet-500/20 flex items-center justify-center mb-4">
            <svg class="w-8 h-8 text-violet-500 dark:text-violet-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.6" d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
            </svg>
          </div>
          <p class="text-sm font-semibold text-slate-800 dark:text-slate-100">
            Начните общение в комнате
          </p>
          <p class="text-xs text-slate-500 dark:text-slate-400 mt-1 max-w-xs">
            Отправляйте текст, перетаскивайте файлы/картинки (до {{ maxUploadMb }} МБ) или записывайте голосовые сообщения.
          </p>
        </div>

        <!-- Messages list -->
        <template v-for="msg in groupedMessages" :key="msg.id">
          <!-- System message -->
          <div v-if="msg.is_system" class="py-2 flex justify-center">
            <span class="px-3 py-1 rounded-full text-[11px] font-medium bg-slate-200/70 dark:bg-white/10 text-slate-600 dark:text-slate-300 backdrop-blur-md">
              {{ msg.text }}
            </span>
          </div>

          <!-- Regular message -->
          <div
            v-else
            :id="`chat-msg-${msg.id}`"
            class="group flex gap-2.5 transition-colors duration-500 rounded-2xl px-1.5 py-0.5"
            :class="[
              msg.isOwn ? 'flex-row-reverse' : 'flex-row',
              msg.isGroupStart ? 'mt-3' : 'mt-0.5',
              highlightedId === msg.id ? 'bg-violet-500/25' : '',
            ]"
          >
            <!-- Avatar column -->
            <div class="w-8 shrink-0 flex flex-col justify-end">
              <div
                v-if="msg.isGroupEnd && !msg.isOwn"
                class="w-8 h-8 rounded-full flex items-center justify-center text-[11px] font-bold text-white shadow-sm"
                :style="{ backgroundColor: msg.avatar_color || '#7c3aed' }"
                :title="msg.sender_name"
              >
                {{ getInitials(msg.sender_name) }}
              </div>
            </div>

            <!-- Message bubble column -->
            <div
              class="max-w-[84%] sm:max-w-[75%] flex flex-col"
              :class="msg.isOwn ? 'items-end' : 'items-start'"
            >
              <!-- Sender name -->
              <div
                v-if="msg.isGroupStart && !msg.isOwn"
                class="flex items-center gap-2 mb-1 px-1"
              >
                <span class="text-xs font-semibold" :style="{ color: msg.avatar_color || '#a78bfa' }">
                  {{ msg.sender_name }}
                </span>
              </div>

              <!-- Bubble + Hover action bar -->
              <div
                class="relative flex items-end gap-1.5"
                :class="msg.isOwn ? 'flex-row-reverse' : 'flex-row'"
              >
                <div
                  class="relative px-3.5 py-2.5 rounded-2xl text-sm leading-relaxed break-words shadow-sm"
                  :class="
                    msg.isOwn
                      ? 'bg-gradient-to-br from-violet-600 to-indigo-600 text-white rounded-br-md shadow-violet-600/20'
                      : 'bg-white/90 dark:bg-white/10 text-slate-800 dark:text-slate-100 border border-slate-200/80 dark:border-white/10 rounded-bl-md backdrop-blur-md'
                  "
                >
                  <!-- Reply quote -->
                  <button
                    v-if="msg.reply_to"
                    type="button"
                    @click="scrollToMessage(msg.reply_to.id)"
                    class="w-full text-left mb-2 px-2.5 py-1.5 rounded-xl border-l-2 text-xs transition"
                    :class="
                      msg.isOwn
                        ? 'bg-black/20 border-cyan-300 text-white/90 hover:bg-black/30'
                        : 'bg-slate-100 dark:bg-black/30 border-violet-500 text-slate-600 dark:text-slate-300 hover:bg-slate-200/70 dark:hover:bg-black/40'
                    "
                  >
                    <p class="font-semibold truncate">{{ msg.reply_to.sender_name }}</p>
                    <p class="truncate opacity-80">{{ msg.reply_to.text || 'Вложение' }}</p>
                  </button>

                  <!-- ATTACHMENT: IMAGE -->
                  <div v-if="msg.attachment && msg.attachment.type === 'image'" class="mb-1.5">
                    <button
                      type="button"
                      @click="lightboxImage = msg.attachment"
                      class="block overflow-hidden rounded-xl border border-black/10 dark:border-white/10 hover:opacity-95 transition"
                    >
                      <img
                        :src="msg.attachment.url"
                        :alt="msg.attachment.name || 'Изображение'"
                        loading="lazy"
                        class="max-h-72 max-w-full object-contain rounded-xl bg-black/10"
                      />
                    </button>
                  </div>

                  <!-- ATTACHMENT: VOICE MESSAGE MINI-PLAYER -->
                  <div
                    v-else-if="msg.attachment && msg.attachment.type === 'voice'"
                    class="flex items-center gap-2.5 min-w-[210px] sm:min-w-[240px] py-1"
                  >
                    <button
                      type="button"
                      @click="toggleVoicePlay(msg)"
                      class="w-9 h-9 rounded-full shrink-0 flex items-center justify-center transition shadow"
                      :class="
                        msg.isOwn
                          ? 'bg-white/20 hover:bg-white/30 text-white'
                          : 'bg-violet-600 hover:bg-violet-500 text-white'
                      "
                      :title="playingVoiceId === msg.id ? 'Пауза' : 'Воспроизвести'"
                    >
                      <svg v-if="playingVoiceId === msg.id" class="w-4 h-4" fill="currentColor" viewBox="0 0 24 24">
                        <path d="M6 4h4v16H6V4zm8 0h4v16h-4V4z" />
                      </svg>
                      <svg v-else class="w-4 h-4 translate-x-0.5" fill="currentColor" viewBox="0 0 24 24">
                        <path d="M8 5v14l11-7z" />
                      </svg>
                    </button>

                    <div class="flex-1 min-w-0 space-y-1">
                      <div
                        class="h-1.5 w-full rounded-full overflow-hidden cursor-pointer"
                        :class="msg.isOwn ? 'bg-white/25' : 'bg-slate-200 dark:bg-white/15'"
                        @click="seekVoice($event, msg)"
                      >
                        <div
                          class="h-full rounded-full transition-[width] duration-100"
                          :class="msg.isOwn ? 'bg-cyan-300' : 'bg-violet-500'"
                          :style="{ width: `${getVoiceProgress(msg.id)}%` }"
                        ></div>
                      </div>
                      <div
                        class="flex items-center justify-between text-[10px] font-mono"
                        :class="msg.isOwn ? 'text-white/80' : 'text-slate-500 dark:text-slate-400'"
                      >
                        <span>🎙️ Голосовое</span>
                        <span>{{ formatVoiceDuration(msg.attachment.duration) }}</span>
                      </div>
                    </div>
                  </div>

                  <!-- ATTACHMENT: FILE CARD -->
                  <a
                    v-else-if="msg.attachment && msg.attachment.url"
                    :href="msg.attachment.url"
                    :download="msg.attachment.name || true"
                    target="_blank"
                    rel="noopener"
                    class="mb-1.5 flex items-center gap-3 p-2.5 rounded-xl border transition"
                    :class="
                      msg.isOwn
                        ? 'bg-black/20 hover:bg-black/30 border-white/15 text-white'
                        : 'bg-slate-100/90 dark:bg-black/30 hover:bg-slate-200/80 dark:hover:bg-black/40 border-slate-200/80 dark:border-white/10 text-slate-800 dark:text-slate-100'
                    "
                  >
                    <div class="w-9 h-9 rounded-xl bg-violet-500/20 flex items-center justify-center shrink-0">
                      <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M7 21h10a2 2 0 002-2V9.414a1 1 0 00-.293-.707l-5.414-5.414A1 1 0 0012.586 3H7a2 2 0 00-2 2v14a2 2 0 002 2z" />
                      </svg>
                    </div>
                    <div class="min-w-0 flex-1">
                      <p class="text-xs font-semibold truncate">{{ msg.attachment.name || 'Файл' }}</p>
                      <p class="text-[10px] opacity-75">{{ formatFileSize(msg.attachment.size) }} · Скачать</p>
                    </div>
                    <svg class="w-4 h-4 shrink-0 opacity-75" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
                    </svg>
                  </a>

                  <!-- Text body (with search match highlight) -->
                  <p v-if="msg.text" class="whitespace-pre-wrap">
                    <template v-for="(part, pIdx) in highlightParts(msg.text)" :key="pIdx">
                      <mark
                        v-if="part.match"
                        class="px-0.5 rounded bg-amber-300 text-slate-950 font-semibold"
                      >{{ part.text }}</mark>
                      <template v-else>{{ part.text }}</template>
                    </template>
                  </p>

                  <!-- Timestamp + Pin indicator -->
                  <div
                    class="mt-1 flex items-center justify-end gap-1.5 text-[10px] select-none"
                    :class="msg.isOwn ? 'text-white/75' : 'text-slate-400'"
                  >
                    <span v-if="msg.is_pinned" title="Закреплено">📌</span>
                    <span>{{ formatMessageTime(msg.created_at) }}</span>
                  </div>
                </div>

                <!-- Hover quick actions (Reply, React, Pin) -->
                <div
                  class="opacity-0 group-hover:opacity-100 focus-within:opacity-100 transition-opacity flex items-center gap-0.5 shrink-0 pb-1"
                >
                  <button
                    type="button"
                    @click="startReply(msg)"
                    class="p-1.5 rounded-lg text-slate-400 hover:text-slate-800 dark:hover:text-white hover:bg-slate-200/80 dark:hover:bg-white/10 transition"
                    title="Ответить"
                  >
                    <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 10h10a8 8 0 018 8v2M3 10l6 6m-6-6l6-6" />
                    </svg>
                  </button>

                  <button
                    type="button"
                    @click="handleTogglePin(msg.id)"
                    class="p-1.5 rounded-lg transition text-xs"
                    :class="
                      msg.is_pinned
                        ? 'text-amber-500 bg-amber-500/15'
                        : 'text-slate-400 hover:text-amber-500 hover:bg-slate-200/80 dark:hover:bg-white/10'
                    "
                    :title="msg.is_pinned ? 'Открепить сообщение' : 'Закрепить сообщение'"
                  >
                    📌
                  </button>

                  <div class="relative">
                    <button
                      type="button"
                      @click.stop="toggleReactionPicker(msg.id)"
                      class="p-1.5 rounded-lg text-slate-400 hover:text-slate-800 dark:hover:text-white hover:bg-slate-200/80 dark:hover:bg-white/10 transition"
                      title="Добавить реакцию"
                    >
                      <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M14.828 14.828a4 4 0 01-5.656 0M9 10h.01M15 10h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                      </svg>
                    </button>

                    <div
                      v-if="openPickerForId === msg.id"
                      @click.stop
                      class="absolute bottom-full mb-1.5 z-30 flex items-center gap-1 p-1.5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-white/15 shadow-xl"
                      :class="msg.isOwn ? 'right-0' : 'left-0'"
                    >
                      <button
                        v-for="emoji in REACTION_EMOJIS"
                        :key="emoji"
                        type="button"
                        @click="selectReaction(msg.id, emoji)"
                        class="w-7 h-7 rounded-xl hover:bg-slate-100 dark:hover:bg-white/10 hover:scale-125 transition flex items-center justify-center text-base"
                      >
                        {{ emoji }}
                      </button>
                    </div>
                  </div>
                </div>
              </div>

              <!-- Reaction pills -->
              <div
                v-if="hasReactions(msg.reactions)"
                class="flex flex-wrap gap-1 mt-1"
                :class="msg.isOwn ? 'justify-end' : 'justify-start'"
              >
                <button
                  v-for="(users, emoji) in filteredReactions(msg.reactions)"
                  :key="emoji"
                  type="button"
                  @click="webrtcStore.toggleChatReaction(msg.id, emoji)"
                  class="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs border transition"
                  :class="
                    isReactedByMe(users)
                      ? 'bg-violet-500/20 border-violet-500/50 text-violet-700 dark:text-violet-200'
                      : 'bg-white/75 dark:bg-white/10 border-slate-200/80 dark:border-white/10 text-slate-700 dark:text-slate-200 hover:border-violet-400/50'
                  "
                >
                  <span>{{ emoji }}</span>
                  <span class="font-medium text-[11px]">{{ users.length }}</span>
                </button>
              </div>
            </div>
          </div>
        </template>
      </div>

      <!-- Jump to bottom floating pill -->
      <button
        v-if="showScrollDown"
        type="button"
        @click="scrollToBottom(true)"
        class="sticky bottom-3 left-1/2 -translate-x-1/2 z-20 px-3.5 py-1.5 rounded-full text-xs font-semibold bg-violet-600 hover:bg-violet-500 text-white shadow-lg shadow-violet-600/30 flex items-center gap-1.5 transition"
      >
        <span>Вниз</span>
        <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 14l-7 7m0 0l-7-7m7 7V3" />
        </svg>
      </button>
    </div>

    <!-- Typing indicator -->
    <div
      v-if="typingText"
      class="px-4 py-1.5 text-xs text-slate-500 dark:text-slate-400 flex items-center gap-2 shrink-0"
      :class="fullMode ? 'max-w-4xl w-full mx-auto' : ''"
    >
      <span class="inline-flex gap-0.5">
        <span class="w-1.5 h-1.5 rounded-full bg-violet-400 animate-bounce" style="animation-delay: 0ms"></span>
        <span class="w-1.5 h-1.5 rounded-full bg-violet-400 animate-bounce" style="animation-delay: 150ms"></span>
        <span class="w-1.5 h-1.5 rounded-full bg-violet-400 animate-bounce" style="animation-delay: 300ms"></span>
      </span>
      <span>{{ typingText }}</span>
    </div>

    <!-- Composer -->
    <div
      class="p-3 sm:p-4 border-t border-slate-200/80 dark:border-white/10 shrink-0 bg-white/75 dark:bg-slate-950/60 backdrop-blur-xl"
    >
      <div :class="fullMode ? 'max-w-4xl mx-auto' : ''">
        <!-- Reply preview bar -->
        <div
          v-if="replyTarget"
          class="mb-2.5 flex items-center justify-between gap-2 px-3 py-2 rounded-xl bg-violet-500/10 border-l-2 border-violet-500 text-xs"
        >
          <div class="min-w-0">
            <p class="font-semibold text-violet-700 dark:text-violet-300 truncate">
              Ответ для {{ replyTarget.sender_name }}
            </p>
            <p class="text-slate-600 dark:text-slate-300 truncate">
              {{ replyTarget.text || 'Вложение' }}
            </p>
          </div>
          <button
            type="button"
            @click="replyTarget = null"
            class="p-1 rounded-lg text-slate-400 hover:text-slate-800 dark:hover:text-white transition shrink-0"
            aria-label="Отменить ответ"
          >
            ✕
          </button>
        </div>

        <!-- Pending File / Image Attachment Preview -->
        <div
          v-if="pendingFile"
          class="mb-2.5 flex items-center justify-between gap-3 px-3 py-2 rounded-xl bg-cyan-500/10 border border-cyan-500/25 text-xs"
        >
          <div class="flex items-center gap-2.5 min-w-0">
            <img
              v-if="pendingPreviewUrl"
              :src="pendingPreviewUrl"
              alt="Превью"
              class="w-10 h-10 rounded-lg object-cover shrink-0 border border-white/10"
            />
            <div v-else class="w-10 h-10 rounded-lg bg-cyan-500/20 text-cyan-600 dark:text-cyan-300 flex items-center justify-center shrink-0">
              <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M15.172 7l-6.586 6.586a2 2 0 102.828 2.828l6.414-6.586a4 4 0 00-5.656-5.656l-6.415 6.585a6 6 0 108.486 8.486L20.5 13" />
              </svg>
            </div>
            <div class="min-w-0">
              <p class="font-semibold truncate">{{ pendingFile.name }}</p>
              <p class="text-[11px] text-slate-500 dark:text-slate-400">
                {{ formatFileSize(pendingFile.size) }}
                <span v-if="isUploading"> · Загрузка...</span>
              </p>
            </div>
          </div>
          <button
            type="button"
            :disabled="isUploading"
            @click="clearPendingFile"
            class="p-1.5 rounded-lg text-slate-400 hover:text-rose-500 transition shrink-0"
            title="Удалить вложение"
          >
            ✕
          </button>
        </div>

        <!-- VOICE RECORDING ACTIVE BAR -->
        <div
          v-if="isRecordingVoice"
          class="flex items-center justify-between gap-3 px-4 py-2.5 rounded-2xl bg-rose-500/15 border border-rose-500/35"
        >
          <div class="flex items-center gap-3 min-w-0">
            <span class="w-3 h-3 rounded-full bg-rose-500 animate-ping shrink-0"></span>
            <span class="font-mono text-sm font-bold text-rose-600 dark:text-rose-300">
              {{ formatVoiceDuration(voiceSeconds) }}
            </span>
            <div class="hidden sm:flex items-center gap-1 h-5">
              <span class="w-1 h-2 bg-rose-400 rounded-full animate-pulse"></span>
              <span class="w-1 h-4 bg-rose-400 rounded-full animate-pulse" style="animation-delay: 120ms"></span>
              <span class="w-1 h-3 bg-rose-400 rounded-full animate-pulse" style="animation-delay: 240ms"></span>
              <span class="w-1 h-5 bg-rose-400 rounded-full animate-pulse" style="animation-delay: 360ms"></span>
              <span class="w-1 h-2.5 bg-rose-400 rounded-full animate-pulse" style="animation-delay: 480ms"></span>
            </div>
            <span class="text-xs text-slate-600 dark:text-slate-300 truncate">Запись голосового...</span>
          </div>

          <div class="flex items-center gap-2 shrink-0">
            <button
              type="button"
              @click="cancelVoiceRecording"
              class="px-3 py-1.5 rounded-xl text-xs font-semibold bg-slate-200/80 dark:bg-white/10 text-slate-700 dark:text-slate-200 hover:bg-slate-300 dark:hover:bg-white/20 transition"
            >
              Отмена
            </button>
            <button
              type="button"
              @click="stopAndSendVoice"
              class="px-3.5 py-1.5 rounded-xl text-xs font-semibold bg-rose-500 hover:bg-rose-400 text-white shadow-md shadow-rose-500/30 transition"
            >
              Отправить
            </button>
          </div>
        </div>

        <!-- STANDARD INPUT ROW -->
        <div v-else class="flex items-end gap-2">
          <!-- File Upload Paperclip -->
          <input
            ref="fileInputRef"
            type="file"
            class="hidden"
            @change="handleFileSelect"
          />
          <button
            type="button"
            :disabled="isUploading"
            @click="fileInputRef?.click()"
            class="w-10 h-10 shrink-0 rounded-2xl flex items-center justify-center bg-slate-200/80 dark:bg-white/10 hover:bg-slate-300/80 dark:hover:bg-white/15 text-slate-700 dark:text-slate-200 disabled:opacity-40 transition"
            :title="`Прикрепить файл или картинку (до ${maxUploadMb} МБ)`"
            aria-label="Прикрепить файл"
          >
            <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M15.172 7l-6.586 6.586a2 2 0 102.828 2.828l6.414-6.586a4 4 0 00-5.656-5.656l-6.415 6.585a6 6 0 108.486 8.486L20.5 13" />
            </svg>
          </button>

          <div class="relative flex-1">
            <textarea
              ref="textareaRef"
              v-model="draft"
              rows="1"
              maxlength="4000"
              placeholder="Написать сообщение или вставить скриншот (Ctrl+V)..."
              @keydown="handleKeydown"
              @input="handleInput"
              @paste="handlePaste"
              class="w-full resize-none max-h-32 px-4 py-2.5 rounded-2xl bg-white/90 dark:bg-slate-900/80 border border-slate-200/90 dark:border-white/10 text-sm text-slate-900 dark:text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-violet-500/60 focus:border-violet-500 transition"
            />
          </div>

          <!-- Voice Message Record Button (shown when draft & file are empty) -->
          <button
            v-if="!draft.trim() && !pendingFile"
            type="button"
            :disabled="isUploading"
            @click="startVoiceRecording"
            class="w-10 h-10 shrink-0 rounded-2xl flex items-center justify-center bg-slate-200/80 dark:bg-white/10 hover:bg-violet-600 hover:text-white text-slate-700 dark:text-slate-200 transition"
            title="Записать голосовое сообщение"
            aria-label="Записать голосовое сообщение"
          >
            <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z" />
            </svg>
          </button>

          <!-- Send Button -->
          <button
            v-else
            type="button"
            :disabled="isUploading || (!draft.trim() && !pendingFile)"
            @click="sendMessage"
            class="w-10 h-10 shrink-0 rounded-2xl flex items-center justify-center text-white bg-gradient-to-br from-violet-600 to-indigo-600 hover:from-violet-500 hover:to-indigo-500 shadow-lg shadow-violet-600/25 disabled:opacity-40 disabled:cursor-not-allowed transition"
            title="Отправить (Enter)"
            aria-label="Отправить сообщение"
          >
            <span
              v-if="isUploading"
              class="w-4 h-4 rounded-full border-2 border-white/30 border-t-white animate-spin"
            ></span>
            <svg v-else class="w-5 h-5 translate-x-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8" />
            </svg>
          </button>
        </div>
      </div>
    </div>

    <!-- IMAGE LIGHTBOX MODAL -->
    <Teleport to="body">
      <div
        v-if="lightboxImage"
        class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/90 backdrop-blur-lg animate-fade-in"
        @click.self="lightboxImage = null"
      >
        <div class="relative max-w-5xl max-h-[90vh] flex flex-col items-center">
          <div class="absolute -top-12 right-0 flex items-center gap-2">
            <a
              :href="lightboxImage.url"
              :download="lightboxImage.name || 'image'"
              target="_blank"
              rel="noopener"
              class="px-3 py-1.5 rounded-xl text-xs font-semibold bg-white/15 hover:bg-white/25 text-white transition"
            >
              Скачать
            </a>
            <button
              type="button"
              @click="lightboxImage = null"
              class="p-2 rounded-xl bg-white/15 hover:bg-white/25 text-white transition"
              aria-label="Закрыть просмотр"
            >
              ✕
            </button>
          </div>
          <img
            :src="lightboxImage.url"
            :alt="lightboxImage.name || 'Изображение'"
            class="max-h-[82vh] max-w-[92vw] object-contain rounded-2xl shadow-2xl border border-white/10"
          />
          <p v-if="lightboxImage.name" class="mt-3 text-xs text-slate-300">
            {{ lightboxImage.name }} · {{ formatFileSize(lightboxImage.size) }}
          </p>
        </div>
      </div>
    </Teleport>
  </section>
</template>

<script setup>
import { ref, computed, watch, nextTick, onMounted, onBeforeUnmount } from 'vue'
import { useGlobalStore } from '../stores/global'
import { useWebRTCStore } from '../stores/webrtc'

const props = defineProps({
  fullMode: {
    type: Boolean,
    default: false,
  },
  roomId: {
    type: String,
    default: '',
  },
  roomName: {
    type: String,
    default: '',
  },
  showHeader: {
    type: Boolean,
    default: true,
  },
})

defineEmits(['close'])

const globalStore = useGlobalStore()
const webrtcStore = useWebRTCStore()

const REACTION_EMOJIS = ['❤️', '👍', '😂', '🔥', '👀', '🎉']

const scrollContainer = ref(null)
const textareaRef = ref(null)
const fileInputRef = ref(null)
const searchInputRef = ref(null)

const draft = ref('')
const replyTarget = ref(null)
const openPickerForId = ref(null)
const highlightedId = ref(null)
const showScrollDown = ref(false)

// Pinned & Search state
const showPinnedDrawer = ref(false)
const showSearch = ref(false)
const searchQuery = ref('')
const searchResults = ref([])
const isSearching = ref(false)
let searchDebounce = null

// File / Drag-and-Drop / Lightbox state
const isDragOver = ref(false)
let dragDepth = 0
const pendingFile = ref(null)
const pendingPreviewUrl = ref('')
const isUploading = ref(false)
const lightboxImage = ref(null)

// Voice recording state
const isRecordingVoice = ref(false)
const voiceSeconds = ref(0)
let mediaRecorder = null
let voiceChunks = []
let voiceStream = null
let voiceTimer = null
let cancelVoiceFlag = false

// Voice playback state
const playingVoiceId = ref(null)
const voiceProgressMap = ref({})
let activeAudioEl = null

// Typing throttle
let typingTimer = null
let isCurrentlyTyping = false

const maxUploadMb = computed(() => Number(globalStore.config?.max_upload_mb) || 20)

const targetRoomId = computed(
  () => props.roomId || webrtcStore.activeChatRoomId || webrtcStore.roomMeta?.room_id || ''
)

const displayRoomName = computed(() => {
  if (props.roomName) return props.roomName
  if (props.fullMode) {
    return (
      webrtcStore.activeChatRoomMeta?.name ||
      webrtcStore.roomMeta?.name ||
      'Групповой чат'
    )
  }
  return 'Чат комнаты'
})

const pinnedList = computed(() => {
  if (Array.isArray(webrtcStore.pinnedMessages) && webrtcStore.pinnedMessages.length > 0) {
    return webrtcStore.pinnedMessages
  }
  return (webrtcStore.messages || []).filter((m) => m.is_pinned)
})

const latestPinned = computed(() => {
  const list = pinnedList.value
  return list.length > 0 ? list[list.length - 1] : null
})

const groupedMessages = computed(() => {
  const list = webrtcStore.messages || []
  const selfId = webrtcStore.localParticipantId

  return list.map((msg, idx) => {
    const prev = idx > 0 ? list[idx - 1] : null
    const next = idx < list.length - 1 ? list[idx + 1] : null
    const isOwn = Boolean(selfId && msg.sender_id === selfId)

    const sameSenderAsPrev =
      prev &&
      !prev.is_system &&
      !msg.is_system &&
      prev.sender_id === msg.sender_id &&
      Math.abs(new Date(msg.created_at) - new Date(prev.created_at)) < 3 * 60 * 1000

    const sameSenderAsNext =
      next &&
      !next.is_system &&
      !msg.is_system &&
      next.sender_id === msg.sender_id &&
      Math.abs(new Date(next.created_at) - new Date(msg.created_at)) < 3 * 60 * 1000

    return {
      ...msg,
      isOwn,
      isGroupStart: !sameSenderAsPrev,
      isGroupEnd: !sameSenderAsNext,
    }
  })
})

const typingText = computed(() => {
  const users = webrtcStore.typingUsers || []
  if (users.length === 0) return ''
  if (users.length === 1) return `${users[0].display_name} печатает...`
  if (users.length === 2) return `${users[0].display_name} и ${users[1].display_name} печатают...`
  return `${users[0].display_name} и ещё ${users.length - 1} печатают...`
})

const getInitials = (name) => {
  const clean = (name || 'Участник').trim()
  const parts = clean.split(/\s+/).filter(Boolean)
  if (parts.length >= 2) return (parts[0][0] + parts[1][0]).toUpperCase()
  return clean.slice(0, 2).toUpperCase() || 'У'
}

const formatMessageTime = (iso) => {
  if (!iso) return ''
  const date = new Date(iso)
  if (Number.isNaN(date.getTime())) return ''
  return date.toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' })
}

const formatFileSize = (bytes) => {
  const n = Number(bytes) || 0
  if (n < 1024) return `${n} Б`
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} КБ`
  return `${(n / (1024 * 1024)).toFixed(1)} МБ`
}

const formatVoiceDuration = (sec) => {
  const total = Math.max(0, Math.round(Number(sec) || 0))
  const m = Math.floor(total / 60)
  const s = total % 60
  return `${m}:${String(s).padStart(2, '0')}`
}

const filteredReactions = (reactions) => {
  if (!reactions || typeof reactions !== 'object') return {}
  const result = {}
  for (const [emoji, users] of Object.entries(reactions)) {
    if (Array.isArray(users) && users.length > 0) {
      result[emoji] = users
    }
  }
  return result
}

const hasReactions = (reactions) => Object.keys(filteredReactions(reactions)).length > 0

const isReactedByMe = (users) => {
  if (!Array.isArray(users) || !webrtcStore.localParticipantId) return false
  return users.includes(webrtcStore.localParticipantId)
}

// Highlight search query matches safely without v-html
const highlightParts = (text) => {
  const q = showSearch.value ? searchQuery.value.trim() : ''
  if (!q) return [{ text, match: false }]
  const escaped = q.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
  const regex = new RegExp(`(${escaped})`, 'gi')
  return String(text)
    .split(regex)
    .filter((s) => s.length > 0)
    .map((segment) => ({
      text: segment,
      match: segment.toLowerCase() === q.toLowerCase(),
    }))
}

const isNearBottom = () => {
  const el = scrollContainer.value
  if (!el) return true
  return el.scrollHeight - el.scrollTop - el.clientHeight < 120
}

const scrollToBottom = (smooth = false) => {
  nextTick(() => {
    const el = scrollContainer.value
    if (!el) return
    el.scrollTo({
      top: el.scrollHeight,
      behavior: smooth ? 'smooth' : 'auto',
    })
    showScrollDown.value = false
  })
}

const handleScroll = () => {
  showScrollDown.value = !isNearBottom()
}

const scrollToMessage = (id) => {
  const target = document.getElementById(`chat-msg-${id}`)
  if (!target) return
  target.scrollIntoView({ behavior: 'smooth', block: 'center' })
  highlightedId.value = id
  setTimeout(() => {
    if (highlightedId.value === id) highlightedId.value = null
  }, 1800)
}

const toggleSearch = () => {
  showSearch.value = !showSearch.value
  if (showSearch.value) {
    nextTick(() => searchInputRef.value?.focus())
  } else {
    clearSearch()
  }
}

const clearSearch = () => {
  searchQuery.value = ''
  searchResults.value = []
}

const handleSearchInput = () => {
  clearTimeout(searchDebounce)
  const q = searchQuery.value.trim()
  if (!q) {
    searchResults.value = []
    return
  }

  searchDebounce = setTimeout(async () => {
    isSearching.value = true
    try {
      if (typeof webrtcStore.searchMessages === 'function' && targetRoomId.value) {
        const res = await webrtcStore.searchMessages(targetRoomId.value, q)
        if (Array.isArray(res)) {
          searchResults.value = res
          isSearching.value = false
          return
        }
        if (Array.isArray(res?.messages)) {
          searchResults.value = res.messages
          isSearching.value = false
          return
        }
      }
    } catch {
      // fallback to local filter below
    }
    const lower = q.toLowerCase()
    searchResults.value = (webrtcStore.messages || []).filter(
      (m) =>
        (m.text && m.text.toLowerCase().includes(lower)) ||
        (m.attachment?.name && m.attachment.name.toLowerCase().includes(lower))
    )
    isSearching.value = false
  }, 260)
}

const handleTogglePin = (messageId) => {
  if (typeof webrtcStore.togglePinMessage === 'function') {
    webrtcStore.togglePinMessage(messageId)
  }
}

const startReply = (msg) => {
  replyTarget.value = {
    id: msg.id,
    sender_name: msg.sender_name,
    text: msg.text || msg.attachment?.name || 'Вложение',
  }
  openPickerForId.value = null
  nextTick(() => textareaRef.value?.focus())
}

const toggleReactionPicker = (msgId) => {
  openPickerForId.value = openPickerForId.value === msgId ? null : msgId
}

const selectReaction = (msgId, emoji) => {
  webrtcStore.toggleChatReaction(msgId, emoji)
  openPickerForId.value = null
}

// ---- File / Image Attachment Handling ----
const attachFile = (file) => {
  if (!file) return
  const limitBytes = maxUploadMb.value * 1024 * 1024
  if (file.size > limitBytes) {
    globalStore.addNotification(
      `Файл слишком большой. Максимальный размер — ${maxUploadMb.value} МБ.`,
      'error',
      4500
    )
    return
  }

  clearPendingFile()
  pendingFile.value = file
  if (file.type && file.type.startsWith('image/')) {
    pendingPreviewUrl.value = URL.createObjectURL(file)
  }
  nextTick(() => textareaRef.value?.focus())
}

const clearPendingFile = () => {
  if (pendingPreviewUrl.value) {
    URL.revokeObjectURL(pendingPreviewUrl.value)
    pendingPreviewUrl.value = ''
  }
  pendingFile.value = null
  if (fileInputRef.value) fileInputRef.value.value = ''
}

const handleFileSelect = (e) => {
  const file = e.target?.files?.[0]
  if (file) attachFile(file)
}

const handleDragEnter = () => {
  dragDepth += 1
  isDragOver.value = true
}

const handleDragLeave = () => {
  dragDepth = Math.max(0, dragDepth - 1)
  if (dragDepth === 0) isDragOver.value = false
}

const handleDrop = (e) => {
  dragDepth = 0
  isDragOver.value = false
  const file = e.dataTransfer?.files?.[0]
  if (file) attachFile(file)
}

const handlePaste = (e) => {
  const items = e.clipboardData?.items
  if (!items) return
  for (const item of items) {
    if (item.kind === 'file') {
      const file = item.getAsFile()
      if (file) {
        e.preventDefault()
        attachFile(file)
        return
      }
    }
  }
}

// ---- Voice Message Recording ----
const cleanupVoiceRecorder = () => {
  clearInterval(voiceTimer)
  voiceTimer = null
  if (voiceStream) {
    voiceStream.getTracks().forEach((t) => t.stop())
    voiceStream = null
  }
  mediaRecorder = null
  isRecordingVoice.value = false
  voiceSeconds.value = 0
}

const startVoiceRecording = async () => {
  if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === 'undefined') {
    globalStore.addNotification('Запись голосовых сообщений не поддерживается в этом браузере', 'error', 4000)
    return
  }

  try {
    voiceStream = await navigator.mediaDevices.getUserMedia({ audio: true, video: false })
    const preferredTypes = ['audio/webm;codecs=opus', 'audio/webm', 'audio/ogg;codecs=opus', 'audio/mp4']
    const mimeType = preferredTypes.find((t) => MediaRecorder.isTypeSupported(t)) || ''

    voiceChunks = []
    cancelVoiceFlag = false
    mediaRecorder = mimeType
      ? new MediaRecorder(voiceStream, { mimeType })
      : new MediaRecorder(voiceStream)

    mediaRecorder.ondataavailable = (ev) => {
      if (ev.data && ev.data.size > 0) voiceChunks.push(ev.data)
    }

    mediaRecorder.onstop = async () => {
      const recordedDuration = Math.max(1, voiceSeconds.value)
      const shouldCancel = cancelVoiceFlag
      const actualMime = mediaRecorder?.mimeType || mimeType || 'audio/webm'
      const chunksCopy = [...voiceChunks]
      cleanupVoiceRecorder()

      if (shouldCancel || chunksCopy.length === 0) return

      const ext = actualMime.includes('ogg') ? 'ogg' : actualMime.includes('mp4') ? 'm4a' : 'webm'
      const blob = new Blob(chunksCopy, { type: actualMime })
      const file = new File([blob], `voice-${Date.now()}.${ext}`, { type: actualMime })

      isUploading.value = true
      try {
        await webrtcStore.uploadMessageAttachment(targetRoomId.value, file, {
          attachmentType: 'voice',
          voiceDuration: recordedDuration,
          replyToId: replyTarget.value?.id || null,
        })
        replyTarget.value = null
        scrollToBottom(true)
      } catch {
        globalStore.addNotification('Не удалось отправить голосовое сообщение', 'error', 4000)
      } finally {
        isUploading.value = false
      }
    }

    mediaRecorder.start(200)
    isRecordingVoice.value = true
    voiceSeconds.value = 0
    voiceTimer = setInterval(() => {
      voiceSeconds.value += 1
      if (voiceSeconds.value >= 300) {
        stopAndSendVoice()
      }
    }, 1000)
  } catch {
    cleanupVoiceRecorder()
    globalStore.addNotification('Нет доступа к микрофону для записи голосового', 'error', 4000)
  }
}

const cancelVoiceRecording = () => {
  cancelVoiceFlag = true
  if (mediaRecorder && mediaRecorder.state !== 'inactive') {
    mediaRecorder.stop()
  } else {
    cleanupVoiceRecorder()
  }
}

const stopAndSendVoice = () => {
  cancelVoiceFlag = false
  if (mediaRecorder && mediaRecorder.state !== 'inactive') {
    mediaRecorder.stop()
  }
}

// ---- Voice Playback ----
const stopActiveAudio = () => {
  if (activeAudioEl) {
    activeAudioEl.pause()
    activeAudioEl = null
  }
  playingVoiceId.value = null
}

const toggleVoicePlay = (msg) => {
  if (!msg.attachment?.url) return
  if (playingVoiceId.value === msg.id && activeAudioEl) {
    activeAudioEl.pause()
    playingVoiceId.value = null
    return
  }

  stopActiveAudio()
  const audio = new Audio(msg.attachment.url)
  activeAudioEl = audio
  playingVoiceId.value = msg.id

  audio.ontimeupdate = () => {
    const dur = audio.duration && Number.isFinite(audio.duration) ? audio.duration : (msg.attachment.duration || 1)
    voiceProgressMap.value[msg.id] = Math.min(100, (audio.currentTime / dur) * 100)
  }
  audio.onended = () => {
    voiceProgressMap.value[msg.id] = 0
    playingVoiceId.value = null
    activeAudioEl = null
  }
  audio.play().catch(() => {
    playingVoiceId.value = null
  })
}

const seekVoice = (event, msg) => {
  if (playingVoiceId.value !== msg.id || !activeAudioEl || !activeAudioEl.duration) return
  const rect = event.currentTarget.getBoundingClientRect()
  const ratio = Math.max(0, Math.min(1, (event.clientX - rect.left) / rect.width))
  activeAudioEl.currentTime = ratio * activeAudioEl.duration
}

const getVoiceProgress = (msgId) => voiceProgressMap.value[msgId] || 0

// ---- Textarea & Send ----
const resizeTextarea = () => {
  const el = textareaRef.value
  if (!el) return
  el.style.height = 'auto'
  el.style.height = `${Math.min(el.scrollHeight, 128)}px`
}

const notifyTyping = (active) => {
  if (active && !isCurrentlyTyping) {
    isCurrentlyTyping = true
    webrtcStore.sendTyping(true)
  } else if (!active && isCurrentlyTyping) {
    isCurrentlyTyping = false
    webrtcStore.sendTyping(false)
  }
}

const handleInput = () => {
  resizeTextarea()
  if (draft.value.trim()) {
    notifyTyping(true)
    clearTimeout(typingTimer)
    typingTimer = setTimeout(() => {
      notifyTyping(false)
    }, 2500)
  } else {
    clearTimeout(typingTimer)
    notifyTyping(false)
  }
}

const handleKeydown = (e) => {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault()
    sendMessage()
  }
}

const sendMessage = async () => {
  const text = draft.value.trim()
  const file = pendingFile.value
  if (!text && !file) return

  if (file) {
    isUploading.value = true
    try {
      const attachmentType = file.type && file.type.startsWith('image/') ? 'image' : 'file'
      const res = await webrtcStore.uploadMessageAttachment(targetRoomId.value, file, {
        text,
        attachmentType,
        replyToId: replyTarget.value?.id || null,
      })
      if (res?.success !== false) {
        clearPendingFile()
        draft.value = ''
        replyTarget.value = null
        clearTimeout(typingTimer)
        notifyTyping(false)
        nextTick(() => {
          resizeTextarea()
          scrollToBottom(true)
        })
      }
    } finally {
      isUploading.value = false
    }
    return
  }

  webrtcStore.sendChatMessage(text, replyTarget.value?.id || null)
  draft.value = ''
  replyTarget.value = null
  clearTimeout(typingTimer)
  notifyTyping(false)
  nextTick(() => {
    resizeTextarea()
    scrollToBottom(true)
  })
}

const closePickers = () => {
  openPickerForId.value = null
}

watch(
  () => webrtcStore.messages.length,
  (newLen, oldLen) => {
    if (newLen > oldLen) {
      const last = webrtcStore.messages[newLen - 1]
      const isOwn = last && last.sender_id === webrtcStore.localParticipantId
      if (isOwn || isNearBottom()) {
        scrollToBottom(oldLen > 0)
      } else {
        showScrollDown.value = true
      }
    }
  }
)

watch(targetRoomId, () => {
  clearSearch()
  showPinnedDrawer.value = false
  replyTarget.value = null
  scrollToBottom(false)
})

onMounted(() => {
  scrollToBottom(false)
  window.addEventListener('click', closePickers)
})

onBeforeUnmount(() => {
  clearTimeout(typingTimer)
  clearTimeout(searchDebounce)
  notifyTyping(false)
  clearPendingFile()
  cleanupVoiceRecorder()
  stopActiveAudio()
  window.removeEventListener('click', closePickers)
})
</script>
