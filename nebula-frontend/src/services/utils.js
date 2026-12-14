// src/services/utils.js - Russian-localized utility functions

function pluralizeRu(n, one, few, many) {
  const abs = Math.abs(n) % 100
  const lastDigit = abs % 10
  if (abs > 10 && abs < 20) return many
  if (lastDigit > 1 && lastDigit < 5) return few
  if (lastDigit === 1) return one
  return many
}

export function formatRelativeTime(dateInput) {
  if (!dateInput) return ''
  const date = dateInput instanceof Date ? dateInput : new Date(dateInput)
  if (Number.isNaN(date.getTime())) return ''

  const diffInSeconds = Math.floor((Date.now() - date.getTime()) / 1000)

  if (diffInSeconds < 15) {
    return 'только что'
  }
  if (diffInSeconds < 60) {
    return 'меньше минуты назад'
  }
  if (diffInSeconds < 3600) {
    const mins = Math.floor(diffInSeconds / 60)
    return `${mins} ${pluralizeRu(mins, 'минуту', 'минуты', 'минут')} назад`
  }
  if (diffInSeconds < 86400) {
    const hours = Math.floor(diffInSeconds / 3600)
    return `${hours} ${pluralizeRu(hours, 'час', 'часа', 'часов')} назад`
  }
  if (diffInSeconds < 86400 * 7) {
    const days = Math.floor(diffInSeconds / 86400)
    return `${days} ${pluralizeRu(days, 'день', 'дня', 'дней')} назад`
  }

  return date.toLocaleDateString('ru-RU', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
  })
}

export function formatTime(dateInput) {
  if (!dateInput) return ''
  const date = dateInput instanceof Date ? dateInput : new Date(dateInput)
  if (Number.isNaN(date.getTime())) return ''

  return date.toLocaleTimeString('ru-RU', {
    hour: '2-digit',
    minute: '2-digit',
  })
}

export function formatDuration(seconds) {
  const total = Math.max(0, Math.floor(Number(seconds) || 0))
  const hrs = Math.floor(total / 3600)
  const mins = Math.floor((total % 3600) / 60)
  const secs = total % 60

  if (hrs > 0) {
    return `${hrs}:${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`
  }
  return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`
}

export async function copyToClipboard(text) {
  if (!text) return { success: false, error: 'Нечего копировать' }
  try {
    if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(String(text))
      return { success: true }
    }
    const textArea = document.createElement('textarea')
    textArea.value = String(text)
    textArea.style.position = 'fixed'
    textArea.style.left = '-999999px'
    textArea.style.top = '-999999px'
    document.body.appendChild(textArea)
    textArea.focus()
    textArea.select()

    const success = document.execCommand('copy')
    textArea.remove()
    return { success }
  } catch (error) {
    console.error('Не удалось скопировать в буфер обмена:', error)
    return { success: false, error: error.message }
  }
}

export function getInitials(name) {
  if (!name || typeof name !== 'string') return 'У'
  const cleaned = name.trim()
  if (!cleaned) return 'У'

  const parts = cleaned.split(/\s+/).filter(Boolean)
  if (parts.length >= 2) {
    return (parts[0][0] + parts[1][0]).toUpperCase()
  }
  return cleaned.slice(0, 2).toUpperCase()
}

export function generateRandomString(length = 8) {
  const chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789'
  let result = ''
  for (let i = 0; i < length; i++) {
    result += chars.charAt(Math.floor(Math.random() * chars.length))
  }
  return result
}

export function debounce(func, wait) {
  let timeout
  return function executedFunction(...args) {
    clearTimeout(timeout)
    timeout = setTimeout(() => {
      func.apply(this, args)
    }, wait)
  }
}

export function throttle(func, limit) {
  let inThrottle = false
  return function throttledFunction(...args) {
    if (!inThrottle) {
      func.apply(this, args)
      inThrottle = true
      setTimeout(() => {
        inThrottle = false
      }, limit)
    }
  }
}

export function isValidUrl(value) {
  try {
    new URL(value)
    return true
  } catch {
    return false
  }
}

export async function generateQRCode(text, options = {}) {
  try {
    const QRCode = await import('qrcode')
    const defaultOptions = {
      width: 240,
      margin: 2,
      color: {
        dark: '#0f1424',
        light: '#ffffff',
      },
    }
    const dataURL = await QRCode.toDataURL(text, { ...defaultOptions, ...options })
    return { success: true, dataURL }
  } catch (error) {
    console.error('Ошибка генерации QR-кода:', error)
    return { success: false, error: error.message }
  }
}

export function isMobileDevice() {
  return /Android|webOS|iPhone|iPad|iPod|BlackBerry|IEMobile|Opera Mini/i.test(
    navigator.userAgent,
  )
}

export function isIOSDevice() {
  return /iPad|iPhone|iPod/.test(navigator.userAgent)
}

export const utils = {
  formatRelativeTime,
  formatTime,
  formatDuration,
  copyToClipboard,
  getInitials,
  generateRandomString,
  debounce,
  throttle,
  isValidUrl,
  generateQRCode,
  isMobileDevice,
  isIOSDevice,
}
