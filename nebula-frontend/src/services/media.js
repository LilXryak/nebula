// src/services/media.js - Media device and error helpers
export const mediaService = {
  async getMediaDevices() {
    try {
      if (!navigator.mediaDevices?.enumerateDevices) {
        return { videoDevices: [], audioDevices: [], audioOutputDevices: [] }
      }
      const devices = await navigator.mediaDevices.enumerateDevices()
      return {
        videoDevices: devices.filter((d) => d.kind === 'videoinput'),
        audioDevices: devices.filter((d) => d.kind === 'audioinput'),
        audioOutputDevices: devices.filter((d) => d.kind === 'audiooutput'),
      }
    } catch (error) {
      console.warn('Не удалось получить список медиаустройств:', error)
      return { videoDevices: [], audioDevices: [], audioOutputDevices: [] }
    }
  },

  async checkMediaPermissions() {
    try {
      if (!navigator.permissions?.query) {
        return { camera: 'unknown', microphone: 'unknown' }
      }
      const [camera, microphone] = await Promise.all([
        navigator.permissions.query({ name: 'camera' }).catch(() => ({ state: 'unknown' })),
        navigator.permissions.query({ name: 'microphone' }).catch(() => ({ state: 'unknown' })),
      ])
      return { camera: camera.state, microphone: microphone.state }
    } catch {
      return { camera: 'unknown', microphone: 'unknown' }
    }
  },

  getMediaErrorMessage(error) {
    switch (error?.name) {
      case 'NotAllowedError':
      case 'PermissionDeniedError':
        return 'Доступ к камере или микрофону запрещён. Разрешите доступ в настройках браузера.'
      case 'NotFoundError':
      case 'DevicesNotFoundError':
        return 'Камера или микрофон не найдены на этом устройстве.'
      case 'NotReadableError':
      case 'TrackStartError':
        return 'Камера или микрофон заняты другим приложением.'
      case 'OverconstrainedError':
        return 'Выбранное устройство не поддерживает запрошенные параметры.'
      case 'SecurityError':
        return 'Доступ к медиаустройствам требует HTTPS или localhost.'
      case 'AbortError':
        return 'Инициализация медиаустройств была прервана.'
      default:
        return 'Не удалось получить доступ к камере или микрофону.'
    }
  },
}
