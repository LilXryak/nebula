// src/services/sounds.js - Lightweight Web Audio synthesizer for Nebula notifications
const SOUND_STORAGE_KEY = 'nebula_sound_enabled'

let audioCtx = null
let soundEnabledState = (() => {
  try {
    return localStorage.getItem(SOUND_STORAGE_KEY) !== 'false'
  } catch {
    return true
  }
})()

export function setSoundsEnabled(enabled) {
  soundEnabledState = Boolean(enabled)
}

export function isSoundsEnabled() {
  return soundEnabledState
}

function getAudioContext() {
  if (typeof window === 'undefined') return null
  const Ctx = window.AudioContext || window.webkitAudioContext
  if (!Ctx) return null
  try {
    if (!audioCtx) {
      audioCtx = new Ctx()
    }
    if (audioCtx.state === 'suspended') {
      audioCtx.resume().catch(() => {})
    }
    return audioCtx
  } catch {
    return null
  }
}

function playTone(freqStart, freqEnd, durationSec, volume = 0.08, type = 'sine', delaySec = 0) {
  if (!soundEnabledState) return
  const ctx = getAudioContext()
  if (!ctx) return

  try {
    const now = ctx.currentTime + delaySec
    const osc = ctx.createOscillator()
    const gain = ctx.createGain()

    osc.type = type
    osc.frequency.setValueAtTime(freqStart, now)
    if (freqEnd && freqEnd !== freqStart) {
      osc.frequency.exponentialRampToValueAtTime(freqEnd, now + durationSec)
    }

    gain.gain.setValueAtTime(0.0001, now)
    gain.gain.exponentialRampToValueAtTime(volume, now + Math.min(0.015, durationSec * 0.25))
    gain.gain.exponentialRampToValueAtTime(0.0001, now + durationSec)

    osc.connect(gain)
    gain.connect(ctx.destination)

    osc.start(now)
    osc.stop(now + durationSec + 0.02)
  } catch {
    // Ignore autoplay / audio context restrictions
  }
}

export function playMessageSound() {
  playTone(660, 660, 0.09, 0.06, 'sine', 0)
  playTone(880, 920, 0.14, 0.055, 'sine', 0.075)
}

export function playJoinSound() {
  playTone(440, 440, 0.09, 0.065, 'triangle', 0)
  playTone(587.33, 587.33, 0.1, 0.065, 'triangle', 0.07)
  playTone(783.99, 783.99, 0.16, 0.06, 'sine', 0.14)
}

export function playLeaveSound() {
  playTone(523.25, 493.88, 0.1, 0.06, 'triangle', 0)
  playTone(349.23, 329.63, 0.16, 0.055, 'sine', 0.09)
}

export function playMuteSound(muted) {
  if (muted) {
    playTone(340, 230, 0.085, 0.06, 'sine', 0)
  } else {
    playTone(420, 580, 0.085, 0.06, 'sine', 0)
  }
}

export function playPttSound(active) {
  if (active) {
    playTone(720, 860, 0.05, 0.045, 'sine', 0)
  } else {
    playTone(520, 410, 0.05, 0.04, 'sine', 0)
  }
}

export const soundService = {
  setSoundsEnabled,
  isSoundsEnabled,
  playMessageSound,
  playJoinSound,
  playLeaveSound,
  playMuteSound,
  playPttSound,
}
