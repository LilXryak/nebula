<template>
  <Teleport to="body">
    <div
      class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/70 backdrop-blur-md animate-fade-in"
      @click.self="$emit('close')"
    >
      <div
        class="glass-card relative w-full max-w-2xl max-h-[90vh] flex flex-col overflow-hidden rounded-3xl bg-white/95 dark:bg-[#0f1424]/95 backdrop-blur-2xl border border-slate-200/80 dark:border-white/10 shadow-2xl text-slate-900 dark:text-white animate-slide-up"
      >
        <!-- Header -->
        <div class="flex items-center justify-between px-6 py-5 border-b border-slate-200/80 dark:border-white/10">
          <div class="flex items-center gap-3">
            <div class="w-10 h-10 rounded-xl bg-gradient-to-br from-violet-600 to-cyan-500 flex items-center justify-center shadow-lg shadow-violet-600/20">
              <svg class="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
              </svg>
            </div>
            <div>
              <h2 class="text-lg font-bold tracking-tight">Настройки сервера Nebula</h2>
              <p class="text-xs text-slate-500 dark:text-slate-400">
                {{ globalStore.isAdmin ? 'Изменения применяются сразу без перезапуска' : 'Защищено паролем администратора' }}
              </p>
            </div>
          </div>

          <div class="flex items-center gap-2">
            <button
              v-if="globalStore.isAdmin"
              type="button"
              @click="handleAdminLock"
              class="px-3 py-1.5 rounded-xl text-xs font-medium bg-slate-200/80 dark:bg-white/10 hover:bg-rose-500/15 hover:text-rose-500 text-slate-600 dark:text-slate-300 transition"
              title="Выйти из режима администратора"
            >
              Заблокировать
            </button>
            <button
              type="button"
              @click="$emit('close')"
              class="p-2 rounded-xl text-slate-500 hover:text-slate-900 dark:text-slate-400 dark:hover:text-white hover:bg-slate-200/70 dark:hover:bg-white/10 transition"
              aria-label="Закрыть настройки"
            >
              <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>
        </div>

        <!-- ADMIN PASSWORD GATE (!globalStore.isAdmin) -->
        <div v-if="!globalStore.isAdmin" class="p-6 sm:p-8">
          <div class="max-w-md mx-auto text-center">
            <div class="w-16 h-16 mx-auto mb-4 rounded-2xl bg-gradient-to-br from-amber-500/20 to-violet-600/20 border border-amber-500/30 flex items-center justify-center">
              <svg class="w-8 h-8 text-amber-500 dark:text-amber-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
              </svg>
            </div>
            <h3 class="text-xl font-bold mb-1.5">Доступ администратора</h3>
            <p class="text-sm text-slate-600 dark:text-slate-400 mb-6">
              Введите пароль администратора, чтобы изменять конфигурацию сервера, пароли и ICE/TURN-серверы.
            </p>

            <div
              v-if="adminError"
              class="mb-4 p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-xs sm:text-sm text-rose-600 dark:text-rose-300 text-left"
            >
              {{ adminError }}
            </div>

            <form @submit.prevent="handleAdminUnlock" class="space-y-4 text-left">
              <div>
                <label class="block text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-1.5">
                  Пароль администратора
                </label>
                <div class="relative">
                  <input
                    v-model="adminPassword"
                    :type="showAdminInput ? 'text' : 'password'"
                    autofocus
                    required
                    placeholder="Введите пароль администратора"
                    class="input-field w-full px-4 pr-11 py-3 rounded-xl bg-white/90 dark:bg-slate-950/70 border border-slate-200 dark:border-white/10 focus:ring-2 focus:ring-violet-500/60 outline-none"
                    :disabled="isUnlocking"
                  />
                  <button
                    type="button"
                    @click="showAdminInput = !showAdminInput"
                    class="absolute inset-y-0 right-0 pr-3.5 flex items-center text-slate-400 hover:text-slate-700 dark:hover:text-white"
                    aria-label="Показать пароль"
                  >
                    <svg v-if="showAdminInput" class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M13.875 18.825A10.05 10.05 0 0112 19c-4.478 0-8.268-2.943-9.543-7a9.97 9.97 0 011.563-3.029m5.858.908a3 3 0 114.243 4.243M3 3l18 18" />
                    </svg>
                    <svg v-else class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
                    </svg>
                  </button>
                </div>
              </div>

              <div class="flex gap-3 pt-1">
                <button
                  type="button"
                  @click="$emit('close')"
                  class="flex-1 py-3 rounded-xl text-sm font-medium bg-slate-200/80 dark:bg-white/10 text-slate-800 dark:text-white transition"
                >
                  Отмена
                </button>
                <button
                  type="submit"
                  :disabled="isUnlocking || !adminPassword.trim()"
                  class="flex-[1.4] py-3 rounded-xl text-sm font-semibold text-white bg-gradient-to-r from-violet-600 to-indigo-600 hover:from-violet-500 hover:to-indigo-500 shadow-lg shadow-violet-600/25 disabled:opacity-50 transition flex items-center justify-center gap-2"
                >
                  <span
                    v-if="isUnlocking"
                    class="w-4 h-4 rounded-full border-2 border-white/30 border-t-white animate-spin"
                  ></span>
                  <span>{{ isUnlocking ? 'Проверяем...' : 'Разблокировать' }}</span>
                </button>
              </div>
            </form>
          </div>
        </div>

        <!-- UNLOCKED ADMIN SETTINGS -->
        <template v-else>
          <!-- Tabs -->
          <div class="px-6 pt-4 pb-2 flex gap-2 border-b border-slate-200/60 dark:border-white/5">
            <button
              type="button"
              @click="activeTab = 'general'"
              class="px-4 py-2 rounded-xl text-sm font-medium transition-all"
              :class="
                activeTab === 'general'
                  ? 'bg-violet-600 text-white shadow-md shadow-violet-600/25'
                  : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-white/10'
              "
            >
              Основные и пароли
            </button>
            <button
              type="button"
              @click="activeTab = 'network'"
              class="px-4 py-2 rounded-xl text-sm font-medium transition-all flex items-center gap-2"
              :class="
                activeTab === 'network'
                  ? 'bg-violet-600 text-white shadow-md shadow-violet-600/25'
                  : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-white/10'
              "
            >
              <span>Сеть (STUN / TURN)</span>
              <span
                class="px-1.5 py-0.5 text-[11px] rounded-md"
                :class="activeTab === 'network' ? 'bg-white/20 text-white' : 'bg-slate-200 dark:bg-white/10'"
              >
                {{ iceServers.length }}
              </span>
            </button>
          </div>

          <!-- Content -->
          <div class="flex-1 overflow-y-auto px-6 py-5 space-y-5">
            <!-- Error banner -->
            <div
              v-if="errorMessage"
              class="p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-600 dark:text-rose-300 text-sm"
            >
              {{ errorMessage }}
            </div>

            <!-- TAB: GENERAL -->
            <div v-if="activeTab === 'general'" class="space-y-5">
              <!-- Site name -->
              <div>
                <label class="block text-sm font-medium text-slate-700 dark:text-slate-200 mb-1.5">
                  Название сервиса
                </label>
                <input
                  v-model="form.site_name"
                  type="text"
                  maxlength="64"
                  placeholder="Nebula"
                  class="input-field w-full px-4 py-2.5 rounded-xl bg-white/80 dark:bg-slate-950/60 border border-slate-200 dark:border-white/10 focus:ring-2 focus:ring-violet-500/60 outline-none"
                />
              </div>

              <!-- Require password toggle -->
              <div class="flex items-center justify-between gap-4 p-4 rounded-2xl bg-slate-100/80 dark:bg-white/5 border border-slate-200/70 dark:border-white/10">
                <div>
                  <p class="text-sm font-semibold">Требовать пароль для входа на сервер</p>
                  <p class="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                    Гости по временным ссылкам всё равно смогут заходить без пароля сервера
                  </p>
                </div>
                <button
                  type="button"
                  role="switch"
                  :aria-checked="form.require_password"
                  @click="form.require_password = !form.require_password"
                  class="relative inline-flex h-6 w-11 shrink-0 rounded-full transition-colors duration-200 focus:outline-none focus:ring-2 focus:ring-violet-500"
                  :class="form.require_password ? 'bg-violet-600' : 'bg-slate-300 dark:bg-slate-700'"
                >
                  <span
                    class="inline-block h-5 w-5 transform rounded-full bg-white shadow transition-transform duration-200 mt-0.5"
                    :class="form.require_password ? 'translate-x-5' : 'translate-x-0.5'"
                  />
                </button>
              </div>

              <!-- Separate Password Changes -->
              <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label class="block text-sm font-medium text-slate-700 dark:text-slate-200 mb-1.5">
                    Пароль входа на сервер
                  </label>
                  <div class="relative">
                    <input
                      v-model="form.new_password"
                      :type="showPassword ? 'text' : 'password'"
                      autocomplete="new-password"
                      placeholder="Новый пароль входа..."
                      class="input-field w-full px-3.5 pr-10 py-2.5 rounded-xl bg-white/80 dark:bg-slate-950/60 border border-slate-200 dark:border-white/10 focus:ring-2 focus:ring-violet-500/60 outline-none text-sm"
                    />
                    <button
                      type="button"
                      @click="showPassword = !showPassword"
                      class="absolute inset-y-0 right-0 pr-3 flex items-center text-slate-400 hover:text-slate-600 dark:hover:text-white"
                      aria-label="Показать пароль входа"
                    >
                      <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
                      </svg>
                    </button>
                  </div>
                  <p class="mt-1 text-[11px] text-slate-500 dark:text-slate-400">
                    Оставьте пустым, чтобы не менять
                  </p>
                </div>

                <div>
                  <label class="block text-sm font-medium text-slate-700 dark:text-slate-200 mb-1.5">
                    Пароль администратора
                  </label>
                  <div class="relative">
                    <input
                      v-model="form.new_admin_password"
                      :type="showAdminNewPassword ? 'text' : 'password'"
                      autocomplete="new-password"
                      placeholder="Новый админ-пароль..."
                      class="input-field w-full px-3.5 pr-10 py-2.5 rounded-xl bg-white/80 dark:bg-slate-950/60 border border-amber-500/30 focus:ring-2 focus:ring-amber-500/60 outline-none text-sm"
                    />
                    <button
                      type="button"
                      @click="showAdminNewPassword = !showAdminNewPassword"
                      class="absolute inset-y-0 right-0 pr-3 flex items-center text-slate-400 hover:text-slate-600 dark:hover:text-white"
                      aria-label="Показать админ-пароль"
                    >
                      <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
                      </svg>
                    </button>
                  </div>
                  <p class="mt-1 text-[11px] text-slate-500 dark:text-slate-400">
                    Для доступа к этой панели настроек
                  </p>
                </div>
              </div>

              <!-- Numeric limits -->
              <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label class="block text-sm font-medium text-slate-700 dark:text-slate-200 mb-1.5">
                    Лимит участников по умолчанию
                  </label>
                  <input
                    v-model.number="form.default_max_participants"
                    type="number"
                    min="2"
                    max="30"
                    class="input-field w-full px-4 py-2.5 rounded-xl bg-white/80 dark:bg-slate-950/60 border border-slate-200 dark:border-white/10 focus:ring-2 focus:ring-violet-500/60 outline-none"
                  />
                  <p class="mt-1 text-xs text-slate-500 dark:text-slate-400">От 2 до 30 участников</p>
                </div>

                <div>
                  <label class="block text-sm font-medium text-slate-700 dark:text-slate-200 mb-1.5">
                    Время жизни временных комнат (ч.)
                  </label>
                  <input
                    v-model.number="form.room_expiry_hours"
                    type="number"
                    min="1"
                    max="720"
                    class="input-field w-full px-4 py-2.5 rounded-xl bg-white/80 dark:bg-slate-950/60 border border-slate-200 dark:border-white/10 focus:ring-2 focus:ring-violet-500/60 outline-none"
                  />
                  <p class="mt-1 text-xs text-slate-500 dark:text-slate-400">Постоянные каналы не истекают</p>
                </div>
              </div>

              <!-- Allow public rooms -->
              <div class="flex items-center justify-between gap-4 p-4 rounded-2xl bg-slate-100/80 dark:bg-white/5 border border-slate-200/70 dark:border-white/10">
                <div>
                  <p class="text-sm font-semibold">Разрешить публичные комнаты</p>
                  <p class="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                    Отображать открытые видеокомнаты и чаты в списке Workspace
                  </p>
                </div>
                <button
                  type="button"
                  role="switch"
                  :aria-checked="form.allow_public_rooms"
                  @click="form.allow_public_rooms = !form.allow_public_rooms"
                  class="relative inline-flex h-6 w-11 shrink-0 rounded-full transition-colors duration-200 focus:outline-none focus:ring-2 focus:ring-violet-500"
                  :class="form.allow_public_rooms ? 'bg-violet-600' : 'bg-slate-300 dark:bg-slate-700'"
                >
                  <span
                    class="inline-block h-5 w-5 transform rounded-full bg-white shadow transition-transform duration-200 mt-0.5"
                    :class="form.allow_public_rooms ? 'translate-x-5' : 'translate-x-0.5'"
                  />
                </button>
              </div>
            </div>

            <!-- TAB: NETWORK (STUN/TURN) -->
            <div v-else class="space-y-4">
              <div class="p-4 rounded-2xl bg-cyan-500/10 border border-cyan-500/25 text-xs sm:text-sm text-cyan-800 dark:text-cyan-200 leading-relaxed">
                <div class="flex items-start gap-2.5">
                  <svg class="w-5 h-5 shrink-0 mt-0.5 text-cyan-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                  </svg>
                  <div>
                    <p class="font-semibold mb-1">Зачем нужны STUN, TURN и TURNS (TLS 5349)?</p>
                    <p class="opacity-90">
                      <strong>STUN</strong> определяет внешний IP для прямого P2P.
                      <strong>TURN / TURNS (TCP+TLS 5349)</strong> ретранслирует трафик, когда провайдер режет UDP или участники находятся за строгим NAT/фаерволом.
                    </p>
                  </div>
                </div>
              </div>

              <div class="space-y-3">
                <div
                  v-for="(server, idx) in iceServers"
                  :key="idx"
                  class="p-4 rounded-2xl bg-slate-100/80 dark:bg-white/5 border border-slate-200/80 dark:border-white/10 space-y-3"
                >
                  <div class="flex items-center justify-between gap-2">
                    <span class="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                      ICE-сервер #{{ idx + 1 }}
                    </span>
                    <button
                      type="button"
                      @click="removeIceServer(idx)"
                      class="text-xs font-medium text-rose-500 hover:text-rose-400 px-2 py-1 rounded-lg hover:bg-rose-500/10 transition"
                    >
                      Удалить
                    </button>
                  </div>

                  <div>
                    <label class="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">
                      URL (STUN / TURN / TURNS)
                    </label>
                    <input
                      v-model="server.urls"
                      type="text"
                      placeholder="turns:turn.example.com:5349?transport=tcp"
                      class="input-field w-full px-3.5 py-2 text-sm rounded-xl bg-white/90 dark:bg-slate-950/70 border border-slate-200 dark:border-white/10 font-mono"
                    />
                  </div>

                  <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    <div>
                      <label class="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">
                        Username (для TURN)
                      </label>
                      <input
                        v-model="server.username"
                        type="text"
                        placeholder="Опционально"
                        class="input-field w-full px-3.5 py-2 text-sm rounded-xl bg-white/90 dark:bg-slate-950/70 border border-slate-200 dark:border-white/10"
                      />
                    </div>
                    <div>
                      <label class="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">
                        Credential / Пароль (для TURN)
                      </label>
                      <input
                        v-model="server.credential"
                        type="text"
                        placeholder="Опционально"
                        class="input-field w-full px-3.5 py-2 text-sm rounded-xl bg-white/90 dark:bg-slate-950/70 border border-slate-200 dark:border-white/10"
                      />
                    </div>
                  </div>
                </div>

                <div
                  v-if="iceServers.length === 0"
                  class="p-6 text-center rounded-2xl border border-dashed border-slate-300 dark:border-white/15 text-sm text-slate-500 dark:text-slate-400"
                >
                  Список пуст — используются системные STUN/TURN из переменных окружения.
                </div>
              </div>

              <div class="flex flex-wrap gap-2">
                <button
                  type="button"
                  @click="addIceServer"
                  class="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-semibold bg-violet-600/15 text-violet-700 dark:text-violet-300 border border-violet-500/30 hover:bg-violet-600/25 transition"
                >
                  <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4" />
                  </svg>
                  Добавить TURN / STUN
                </button>
                <button
                  type="button"
                  @click="addGoogleStunPreset"
                  class="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-medium bg-slate-200/80 dark:bg-white/10 text-slate-700 dark:text-slate-200 hover:bg-slate-200 dark:hover:bg-white/15 transition"
                >
                  + Google STUN (по умолчанию)
                </button>
              </div>
            </div>
          </div>

          <!-- Footer -->
          <div class="px-6 py-4 border-t border-slate-200/80 dark:border-white/10 flex items-center justify-end gap-3 bg-slate-50/70 dark:bg-slate-950/40">
            <button
              type="button"
              @click="$emit('close')"
              class="px-4 py-2.5 rounded-xl text-sm font-medium bg-slate-200/80 hover:bg-slate-200 dark:bg-white/10 dark:hover:bg-white/15 text-slate-700 dark:text-slate-200 transition"
            >
              Отмена
            </button>
            <button
              type="button"
              :disabled="isSaving"
              @click="handleSave"
              class="px-5 py-2.5 rounded-xl text-sm font-semibold text-white bg-gradient-to-r from-violet-600 to-indigo-600 hover:from-violet-500 hover:to-indigo-500 shadow-lg shadow-violet-600/25 disabled:opacity-50 transition flex items-center gap-2"
            >
              <span
                v-if="isSaving"
                class="w-4 h-4 rounded-full border-2 border-white/30 border-t-white animate-spin"
              ></span>
              <span>{{ isSaving ? 'Сохраняем...' : 'Сохранить настройки' }}</span>
            </button>
          </div>
        </template>
      </div>
    </div>
  </Teleport>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useGlobalStore } from '../stores/global'

const emit = defineEmits(['close', 'saved'])
const globalStore = useGlobalStore()

const activeTab = ref('general')
const showPassword = ref(false)
const showAdminNewPassword = ref(false)
const isSaving = ref(false)
const errorMessage = ref('')

// Admin unlock form
const adminPassword = ref('')
const showAdminInput = ref(false)
const isUnlocking = ref(false)
const adminError = ref('')

const form = reactive({
  site_name: 'Nebula',
  require_password: true,
  new_password: '',
  new_admin_password: '',
  default_max_participants: 12,
  room_expiry_hours: 24,
  allow_public_rooms: true,
})

const iceServers = ref([])

const hydrateFromSource = (src, preferRawIce = false) => {
  const cfg = src || {}
  form.site_name = cfg.site_name || 'Nebula'
  form.require_password = cfg.require_password !== undefined ? Boolean(cfg.require_password) : true
  form.new_password = ''
  form.new_admin_password = ''
  form.default_max_participants = Number(cfg.default_max_participants) || 12
  form.room_expiry_hours = Number(cfg.room_expiry_hours) || 24
  form.allow_public_rooms = cfg.allow_public_rooms !== undefined ? Boolean(cfg.allow_public_rooms) : true

  const rawIce = preferRawIce
    ? (Array.isArray(cfg.ice_servers_json) ? cfg.ice_servers_json : [])
    : (Array.isArray(cfg.ice_servers_json) && cfg.ice_servers_json.length > 0
        ? cfg.ice_servers_json
        : Array.isArray(cfg.ice_servers)
          ? cfg.ice_servers
          : [])

  iceServers.value = rawIce.map((item) => ({
    urls: Array.isArray(item.urls) ? item.urls.join(', ') : (item.urls || ''),
    username: item.username || '',
    credential: item.credential || '',
  }))
}

const loadAdminSettings = async () => {
  hydrateFromSource(globalStore.config, false)
  try {
    const res = await globalStore.getSettings()
    if (res?.success && res.data) {
      hydrateFromSource(res.data, true)
      return
    }
    if (res?.code === 'ADMIN_REQUIRED') {
      adminError.value = ''
      return
    }
  } catch {
    // ignore
  }
}

const handleAdminUnlock = async () => {
  adminError.value = ''
  if (!adminPassword.value.trim()) return

  isUnlocking.value = true
  try {
    const res = await globalStore.adminLogin(adminPassword.value)
    if (res?.success) {
      adminPassword.value = ''
      await loadAdminSettings()
    } else {
      adminError.value = res?.error || 'Неверный пароль администратора'
      adminPassword.value = ''
    }
  } catch (err) {
    adminError.value = err?.message || 'Ошибка проверки пароля администратора'
  } finally {
    isUnlocking.value = false
  }
}

const handleAdminLock = async () => {
  await globalStore.adminLogout()
  adminPassword.value = ''
  adminError.value = ''
}

onMounted(async () => {
  if (globalStore.isAdmin) {
    await loadAdminSettings()
  }
})

const addIceServer = () => {
  iceServers.value.push({
    urls: '',
    username: '',
    credential: '',
  })
}

const addGoogleStunPreset = () => {
  const exists = iceServers.value.some((s) => s.urls.includes('stun.l.google.com'))
  if (!exists) {
    iceServers.value.push({
      urls: 'stun:stun.l.google.com:19302',
      username: '',
      credential: '',
    })
  }
}

const removeIceServer = (index) => {
  iceServers.value.splice(index, 1)
}

const handleSave = async () => {
  errorMessage.value = ''

  const normalizedIce = iceServers.value
    .map((s) => {
      const urlsList = String(s.urls || '')
        .split(',')
        .map((u) => u.trim())
        .filter(Boolean)
      if (!urlsList.length) return null
      const entry = {
        urls: urlsList.length === 1 ? urlsList[0] : urlsList,
      }
      if (s.username && s.username.trim()) entry.username = s.username.trim()
      if (s.credential && s.credential.trim()) entry.credential = s.credential.trim()
      return entry
    })
    .filter(Boolean)

  const payload = {
    site_name: form.site_name.trim() || 'Nebula',
    require_password: Boolean(form.require_password),
    default_max_participants: Math.max(2, Math.min(30, Number(form.default_max_participants) || 12)),
    room_expiry_hours: Math.max(1, Math.min(720, Number(form.room_expiry_hours) || 24)),
    allow_public_rooms: Boolean(form.allow_public_rooms),
    ice_servers_json: normalizedIce,
  }

  if (form.new_password && form.new_password.trim()) {
    payload.new_password = form.new_password.trim()
  }
  if (form.new_admin_password && form.new_admin_password.trim()) {
    payload.new_admin_password = form.new_admin_password.trim()
  }

  isSaving.value = true
  try {
    const result = await globalStore.updateSettings(payload)
    if (result?.code === 'ADMIN_REQUIRED') {
      adminError.value = 'Сессия администратора истекла. Введите пароль администратора снова.'
      return
    }
    if (result?.success !== false) {
      emit('saved')
      emit('close')
    } else {
      errorMessage.value = result?.error || 'Не удалось сохранить настройки'
    }
  } catch (err) {
    errorMessage.value = err?.message || 'Ошибка при сохранении настроек'
  } finally {
    isSaving.value = false
  }
}
</script>
