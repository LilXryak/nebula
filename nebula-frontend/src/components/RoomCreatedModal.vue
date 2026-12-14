<template>
  <Teleport to="body">
    <div
      class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/70 backdrop-blur-md animate-fade-in"
      @click.self="$emit('close')"
    >
      <div
        class="glass-card relative w-full max-w-lg rounded-3xl p-6 sm:p-7 bg-white/95 dark:bg-[#0f1424]/95 backdrop-blur-2xl border border-slate-200/80 dark:border-white/10 shadow-2xl text-slate-900 dark:text-white animate-slide-up"
      >
        <!-- Close button -->
        <button
          type="button"
          @click="$emit('close')"
          class="absolute top-4 right-4 p-2 rounded-xl text-slate-400 hover:text-slate-900 dark:hover:text-white hover:bg-slate-200/70 dark:hover:bg-white/10 transition"
          aria-label="Закрыть"
        >
          <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>

        <!-- Success header -->
        <div class="text-center mb-6">
          <div
            class="w-16 h-16 mx-auto mb-4 rounded-2xl flex items-center justify-center shadow-lg"
            :class="
              room.room_type === 'chat'
                ? 'bg-gradient-to-br from-cyan-500 to-blue-600 shadow-cyan-500/30'
                : 'bg-gradient-to-br from-violet-600 to-indigo-600 shadow-violet-600/30'
            "
          >
            <svg class="w-8 h-8 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.2" d="M5 13l4 4L19 7" />
            </svg>
          </div>

          <div class="flex items-center justify-center gap-2 mb-2">
            <span
              class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border"
              :class="
                room.room_type === 'chat'
                  ? 'bg-cyan-500/15 text-cyan-700 dark:text-cyan-300 border-cyan-500/30'
                  : 'bg-violet-500/15 text-violet-700 dark:text-violet-300 border-violet-500/30'
              "
            >
              {{ room.room_type === 'chat' ? 'Групповой чат' : 'Видеозвонок + чат' }}
            </span>
            <span
              v-if="room.has_passcode"
              class="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-medium bg-amber-500/15 text-amber-700 dark:text-amber-300 border border-amber-500/30"
            >
              <svg class="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
              </svg>
              С паролем
            </span>
          </div>

          <h3 class="text-xl font-bold tracking-tight">
            {{ room.name || 'Комната создана!' }}
          </h3>
          <p class="text-sm text-slate-500 dark:text-slate-400 mt-1">
            Поделитесь кодом, ссылкой или QR-кодом с участниками
          </p>
        </div>

        <!-- Short code -->
        <div class="mb-4">
          <label class="block text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-1.5">
            Код комнаты
          </label>
          <div class="flex items-center gap-2">
            <button
              type="button"
              @click="copyCode"
              class="flex-1 px-4 py-3 rounded-xl bg-slate-100 dark:bg-slate-950/70 border border-slate-200 dark:border-white/10 font-mono text-2xl font-bold tracking-[0.28em] text-center text-violet-700 dark:text-violet-300 hover:border-violet-500/50 transition"
              title="Нажмите, чтобы скопировать код"
            >
              {{ room.short_code }}
            </button>
            <button
              type="button"
              @click="copyCode"
              class="px-4 py-3.5 rounded-xl text-sm font-semibold min-w-[116px] transition"
              :class="
                codeCopied
                  ? 'bg-emerald-500 text-white'
                  : 'bg-slate-200/80 hover:bg-slate-200 dark:bg-white/10 dark:hover:bg-white/15 text-slate-800 dark:text-white'
              "
            >
              {{ codeCopied ? 'Скопировано!' : 'Копировать' }}
            </button>
          </div>
        </div>

        <!-- Invite Link -->
        <div class="mb-5">
          <label class="block text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-1.5">
            Ссылка-приглашение
          </label>
          <div class="flex items-center gap-2">
            <input
              :value="inviteUrl"
              readonly
              class="flex-1 px-3.5 py-2.5 rounded-xl bg-slate-100 dark:bg-slate-950/70 border border-slate-200 dark:border-white/10 text-xs sm:text-sm text-slate-700 dark:text-slate-200 font-mono truncate focus:outline-none"
            />
            <button
              type="button"
              @click="copyLink"
              class="px-4 py-2.5 rounded-xl text-sm font-semibold min-w-[116px] transition"
              :class="
                linkCopied
                  ? 'bg-emerald-500 text-white'
                  : 'bg-slate-200/80 hover:bg-slate-200 dark:bg-white/10 dark:hover:bg-white/15 text-slate-800 dark:text-white'
              "
            >
              {{ linkCopied ? 'Скопировано!' : 'Копировать' }}
            </button>
          </div>
        </div>

        <!-- QR Code -->
        <div v-if="qrDataUrl" class="mb-6 flex flex-col items-center">
          <div class="p-3 bg-white rounded-2xl shadow-md border border-slate-200/80">
            <img :src="qrDataUrl" alt="QR-код комнаты" class="w-32 h-32 block" />
          </div>
          <span class="mt-2 text-xs text-slate-500 dark:text-slate-400">
            Отсканируйте камерой телефона для быстрого входа
          </span>
        </div>

        <!-- Actions -->
        <div class="flex flex-col sm:flex-row gap-3">
          <button
            type="button"
            @click="$emit('close')"
            class="sm:flex-1 py-3 px-4 rounded-xl text-sm font-medium bg-slate-200/80 hover:bg-slate-200 dark:bg-white/10 dark:hover:bg-white/15 text-slate-800 dark:text-white transition"
          >
            Закрыть
          </button>
          <button
            type="button"
            @click="enterRoom"
            class="sm:flex-[1.4] py-3 px-5 rounded-xl text-sm font-semibold text-white bg-gradient-to-r from-violet-600 to-indigo-600 hover:from-violet-500 hover:to-indigo-500 shadow-lg shadow-violet-600/30 transition flex items-center justify-center gap-2"
          >
            <span>Перейти в комнату</span>
            <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 7l5 5m0 0l-5 5m5-5H6" />
            </svg>
          </button>
        </div>

        <!-- Expiry footer -->
        <div
          v-if="expiryText"
          class="mt-5 pt-4 border-t border-slate-200/70 dark:border-white/10 text-center text-xs text-slate-500 dark:text-slate-400"
        >
          Комната активна ещё {{ expiryText }} · До {{ room.max_participants || 12 }} участников
        </div>
      </div>
    </div>
  </Teleport>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import QRCode from 'qrcode'
import { useGlobalStore } from '../stores/global'

const props = defineProps({
  room: {
    type: Object,
    required: true,
  },
})

const emit = defineEmits(['close'])

const router = useRouter()
const globalStore = useGlobalStore()

const codeCopied = ref(false)
const linkCopied = ref(false)
const qrDataUrl = ref('')

const inviteUrl = computed(() => {
  const code = props.room?.short_code || props.room?.room_id
  if (code) {
    return `${window.location.origin}/join/${code}`
  }
  return props.room?.room_url || window.location.origin
})

const expiryText = computed(() => {
  if (!props.room?.expires_at) return ''
  const expiry = new Date(props.room.expires_at)
  const diffMs = expiry.getTime() - Date.now()
  if (Number.isNaN(diffMs) || diffMs <= 0) return 'меньше часа'
  const hours = Math.ceil(diffMs / (1000 * 60 * 60))
  if (hours <= 1) return 'меньше 1 часа'
  if (hours < 24) return `${hours} ч.`
  const days = Math.ceil(hours / 24)
  return `${days} дн.`
})

const generateQr = async () => {
  try {
    qrDataUrl.value = await QRCode.toDataURL(inviteUrl.value, {
      width: 240,
      margin: 1,
      color: {
        dark: '#0f1424',
        light: '#ffffff',
      },
    })
  } catch {
    qrDataUrl.value = props.room?.qr_code || ''
  }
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

const copyCode = async () => {
  const ok = await writeClipboard(props.room.short_code || '')
  if (ok) {
    codeCopied.value = true
    globalStore.addNotification('Код комнаты скопирован', 'success', 2200)
    setTimeout(() => {
      codeCopied.value = false
    }, 2000)
  }
}

const copyLink = async () => {
  const ok = await writeClipboard(inviteUrl.value)
  if (ok) {
    linkCopied.value = true
    globalStore.addNotification('Ссылка-приглашение скопирована', 'success', 2200)
    setTimeout(() => {
      linkCopied.value = false
    }, 2000)
  }
}

const enterRoom = () => {
  const mode = props.room?.room_type === 'chat' ? 'chat' : 'call'
  emit('close')
  router.push({
    name: 'VideoCall',
    params: { roomId: props.room.room_id },
    query: { mode },
  })
}

onMounted(generateQr)
watch(() => props.room, generateQr)
</script>
