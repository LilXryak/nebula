// src/composables/useMediaDevices.js - Reactive media device composable
import { ref, onMounted, onUnmounted } from 'vue'
import { mediaService } from '../services/media'

export function useMediaDevices() {
  const videoDevices = ref([])
  const audioDevices = ref([])
  const audioOutputDevices = ref([])
  const selectedVideoDevice = ref('')
  const selectedAudioDevice = ref('')
  const selectedAudioOutputDevice = ref('')

  let deviceChangeHandler = null

  const loadDevices = async () => {
    const devices = await mediaService.getMediaDevices()
    videoDevices.value = devices.videoDevices
    audioDevices.value = devices.audioDevices
    audioOutputDevices.value = devices.audioOutputDevices

    if (videoDevices.value.length > 0 && !selectedVideoDevice.value) {
      selectedVideoDevice.value = videoDevices.value[0].deviceId
    }
    if (audioDevices.value.length > 0 && !selectedAudioDevice.value) {
      selectedAudioDevice.value = audioDevices.value[0].deviceId
    }
    if (audioOutputDevices.value.length > 0 && !selectedAudioOutputDevice.value) {
      selectedAudioOutputDevice.value = audioOutputDevices.value[0].deviceId
    }
  }

  const refreshDevices = async () => {
    await loadDevices()
  }

  onMounted(() => {
    loadDevices()
    if (navigator.mediaDevices?.addEventListener) {
      deviceChangeHandler = () => loadDevices()
      navigator.mediaDevices.addEventListener('devicechange', deviceChangeHandler)
    }
  })

  onUnmounted(() => {
    if (deviceChangeHandler && navigator.mediaDevices?.removeEventListener) {
      navigator.mediaDevices.removeEventListener('devicechange', deviceChangeHandler)
    }
  })

  return {
    videoDevices,
    audioDevices,
    audioOutputDevices,
    selectedVideoDevice,
    selectedAudioDevice,
    selectedAudioOutputDevice,
    refreshDevices,
    loadDevices,
  }
}
