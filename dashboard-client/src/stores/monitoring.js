import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import axios from 'axios'
import { decode } from '@msgpack/msgpack'

const API_BASE = import.meta.env.VITE_API_BASE_URL || ''

export const useMonitoringStore = defineStore('monitoring', () => {
  const devices = ref([])
  const selectedDevice = ref(null)
  const spectrumData = ref([])
  const anomalyData = ref([])
  const vibrationData = ref([])
  const websocket = ref(null)
  const connectionStatus = ref('disconnected')
  
  const topologyData = ref([])
  const topologyLoading = ref(false)
  const topologyProgress = ref(0)
  const topologyError = ref(null)
  
  const faultAnalysis = ref({
    active: false,
    deviceId: null,
    status: null,
    progress: 0,
    result: null,
    history: [],
    error: null
  })
  
  const stats = ref({
    totalDevices: 0,
    onlineDevices: 0,
    warningDevices: 0,
    criticalDevices: 0
  })

  const deviceStatusMap = computed(() => {
    const map = {}
    devices.value.forEach(d => {
      map[d.device_id] = d
    })
    return map
  })

  async function fetchDevices() {
    try {
      const response = await axios.get(`${API_BASE}/api/v1/devices`)
      devices.value = response.data.devices || []
      updateStats()
    } catch (error) {
      console.error('Failed to fetch devices:', error)
    }
  }

  async function fetchDeviceData(deviceId) {
    try {
      const [vibration, spectrum, anomaly] = await Promise.all([
        axios.get(`${API_BASE}/api/v1/data/${deviceId}?limit=10`),
        axios.get(`${API_BASE}/api/v1/spectrum/${deviceId}?limit=20`),
        axios.get(`${API_BASE}/api/v1/anomaly/${deviceId}?limit=50`)
      ])
      vibrationData.value = vibration.data.data || []
      spectrumData.value = spectrum.data.spectrum_data || []
      anomalyData.value = anomaly.data.anomalies || []
      selectedDevice.value = deviceId
    } catch (error) {
      console.error('Failed to fetch device data:', error)
    }
  }

  async function fetchTopologyData(options = {}) {
    const {
      maxPoints = 200,
      maxDevices = 10000,
      useBinary = true,
      useStreaming = true,
      useBatches = false,
      batchSize = 100
    } = options

    topologyLoading.value = true
    topologyError.value = null
    topologyProgress.value = 0
    topologyData.value = []

    try {
      if (useBatches) {
        await fetchTopologyInBatches(maxPoints, batchSize)
      } else if (useBinary) {
        await fetchTopologyBinary(maxPoints, maxDevices)
      } else if (useStreaming) {
        await fetchTopologyStreaming(maxPoints, maxDevices)
      } else {
        await fetchTopologyJson(maxPoints, maxDevices)
      }
    } catch (error) {
      console.error('Failed to fetch topology data:', error)
      topologyError.value = error.message
    } finally {
      topologyLoading.value = false
    }
  }

  async function fetchTopologyBinary(maxPoints, maxDevices) {
    const response = await axios.get(
      `${API_BASE}/api/v3/spectrum/spatial-topology/binary`,
      {
        params: { max_points: maxPoints, max_devices: maxDevices },
        responseType: 'arraybuffer',
        headers: {
          'Accept': 'application/msgpack',
          'Accept-Encoding': 'gzip'
        }
      }
    )

    const originalSize = response.headers['x-original-size']
    const deviceCount = response.headers['x-device-count']
    
    console.log(`Received ${response.data.byteLength} bytes (original: ${originalSize}, devices: ${deviceCount})`)

    const decoded = decode(new Uint8Array(response.data))
    topologyData.value = decoded.devices || []
    topologyProgress.value = 100
    
    updateStatsFromTopology()
  }

  async function fetchTopologyStreaming(maxPoints, maxDevices) {
    const response = await fetch(
      `${API_BASE}/api/v3/spectrum/spatial-topology?max_points=${maxPoints}&max_devices=${maxDevices}&stream=true`,
      {
        headers: {
          'Accept': 'application/json'
        }
      }
    )

    const reader = response.body.getReader()
    const decoder = new TextDecoder()
    let buffer = ''
    let devicesReceived = 0
    let inArray = false
    let braceCount = 0
    let currentObject = ''

    while (true) {
      const { done, value } = await reader.read()
      if (done) break

      buffer += decoder.decode(value, { stream: true })

      if (!inArray) {
        const arrayStart = buffer.indexOf('[')
        if (arrayStart !== -1) {
          buffer = buffer.slice(arrayStart + 1)
          inArray = true
        } else {
          continue
        }
      }

      let i = 0
      while (i < buffer.length) {
        if (buffer[i] === '{') {
          if (braceCount === 0) {
            currentObject = '{'
          } else {
            currentObject += '{'
          }
          braceCount++
        } else if (buffer[i] === '}') {
          braceCount--
          currentObject += '}'
          
          if (braceCount === 0) {
            try {
              const device = JSON.parse(currentObject)
              topologyData.value.push(device)
              devicesReceived++
              
              if (devicesReceived % 100 === 0) {
                topologyProgress.value = Math.min(99, (devicesReceived / maxDevices) * 100)
                updateStatsFromTopology()
              }
            } catch (e) {
              console.warn('Failed to parse device JSON:', e)
            }
            currentObject = ''
          }
        } else if (braceCount > 0) {
          currentObject += buffer[i]
        }
        i++
      }

      if (braceCount === 0) {
        buffer = buffer.slice(i)
      }
    }

    topologyProgress.value = 100
    updateStatsFromTopology()
  }

  async function fetchTopologyJson(maxPoints, maxDevices) {
    const response = await axios.get(
      `${API_BASE}/api/v3/spectrum/spatial-topology`,
      {
        params: { max_points: maxPoints, max_devices: maxDevices, stream: false },
        headers: {
          'Accept-Encoding': 'gzip'
        }
      }
    )

    topologyData.value = response.data.devices || []
    topologyProgress.value = 100
    updateStatsFromTopology()
  }

  async function fetchTopologyInBatches(maxPoints, batchSize) {
    topologyData.value = []
    
    const firstBatch = await fetchBatch(0, batchSize, maxPoints)
    const totalBatches = firstBatch.total_batches || 1
    
    for (let i = 0; i < totalBatches; i++) {
      const batchData = i === 0 ? firstBatch : await fetchBatch(i, batchSize, maxPoints)
      topologyData.value = topologyData.value.concat(batchData.devices || [])
      topologyProgress.value = ((i + 1) / totalBatches) * 100
      
      if (i % 5 === 0) {
        updateStatsFromTopology()
      }
      
      await new Promise(resolve => setTimeout(resolve, 10))
    }
    
    topologyProgress.value = 100
    updateStatsFromTopology()
  }

  async function fetchBatch(batchId, batchSize, maxPoints) {
    const response = await axios.get(
      `${API_BASE}/api/v3/spectrum/batch/${batchId}`,
      {
        params: { batch_size: batchSize, max_points: maxPoints },
        responseType: 'arraybuffer',
        headers: { 'Accept': 'application/msgpack' }
      }
    )
    
    return decode(new Uint8Array(response.data))
  }

  function updateStats() {
    const online = devices.value.filter(d => d.status === 'online').length
    const warning = devices.value.filter(d => d.status === 'warning').length
    const critical = devices.value.filter(d => d.status === 'critical').length
    
    stats.value = {
      totalDevices: devices.value.length,
      onlineDevices: online,
      warningDevices: warning,
      criticalDevices: critical
    }
  }

  function updateStatsFromTopology() {
    const data = topologyData.value
    const critical = data.filter(d => d.anomaly_level === 'critical' || d.anomaly_score > 0.7).length
    const warning = data.filter(d => 
      (d.anomaly_level === 'warning' || (d.anomaly_score >= 0.4 && d.anomaly_score <= 0.7))
    ).length
    const online = data.length - critical - warning
    
    stats.value = {
      totalDevices: data.length,
      onlineDevices: Math.max(0, online),
      warningDevices: warning,
      criticalDevices: critical
    }
  }

  function connectWebSocket() {
    const wsUrl = (API_BASE || window.location.origin).replace('http', 'ws') + '/api/v1/ws'
    websocket.value = new WebSocket(wsUrl)

    websocket.value.onopen = () => {
      connectionStatus.value = 'connected'
      console.log('WebSocket connected')
    }

    websocket.value.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data)
        if (data.type === 'anomaly') {
          handleAnomalyUpdate(data.data)
        } else if (data.type === 'spectrum') {
          handleSpectrumUpdate(data.data)
        } else if (data.type === 'fault_analysis_complete') {
          handleFaultAnalysisComplete(data)
        } else if (data.device_id) {
          handleVibrationUpdate(data)
        }
      } catch (error) {
        console.error('WebSocket message error:', error)
      }
    }

    websocket.value.onerror = (error) => {
      connectionStatus.value = 'error'
      console.error('WebSocket error:', error)
    }

    websocket.value.onclose = () => {
      connectionStatus.value = 'disconnected'
      console.log('WebSocket disconnected')
      setTimeout(connectWebSocket, 5000)
    }
  }

  function handleVibrationUpdate(data) {
    const existing = vibrationData.value.find(v => v.timestamp === data.timestamp)
    if (!existing) {
      vibrationData.value.unshift(data)
      if (vibrationData.value.length > 50) {
        vibrationData.value.pop()
      }
    }
  }

  function handleSpectrumUpdate(data) {
    if (data.device_id === selectedDevice.value) {
      spectrumData.value.unshift(data)
      if (spectrumData.value.length > 50) {
        spectrumData.value.pop()
      }
    }
  }

  function handleAnomalyUpdate(data) {
    if (data.device_id === selectedDevice.value) {
      anomalyData.value.unshift(data)
      if (anomalyData.value.length > 100) {
        anomalyData.value.pop()
      }
    }
    
    const device = devices.value.find(d => d.device_id === data.device_id)
    if (device) {
      device.status = data.level
      device.last_anomaly_score = data.score
      device.last_update = new Date().toISOString()
      updateStats()
    }
  }

  function disconnectWebSocket() {
    if (websocket.value) {
      websocket.value.close()
    }
  }

  function clearTopologyData() {
    topologyData.value = []
    topologyProgress.value = 0
    topologyError.value = null
  }

  async function triggerFaultTraceback(deviceId, durationMinutes = 5) {
    try {
      faultAnalysis.value = {
        active: true,
        deviceId,
        status: 'queued',
        progress: 0,
        result: null,
        history: faultAnalysis.value.history,
        error: null
      }

      const response = await axios.post(
        `${API_BASE}/api/v3/fault/traceback/${deviceId}?duration_minutes=${durationMinutes}`
      )

      pollAnalysisStatus(deviceId)
      
      return response.data
    } catch (error) {
      console.error('Failed to trigger fault traceback:', error)
      faultAnalysis.value.error = error.message
      throw error
    }
  }

  async function pollAnalysisStatus(deviceId) {
    const maxAttempts = 120
    let attempts = 0

    while (attempts < maxAttempts) {
      try {
        const response = await axios.get(
          `${API_BASE}/api/v3/fault/status/${deviceId}`
        )
        
        const status = response.data
        faultAnalysis.value.status = status.status
        faultAnalysis.value.progress = status.progress || 0
        faultAnalysis.value.error = status.status === 'failed' ? status.message : null

        if (status.status === 'completed') {
          await fetchFaultHistory(deviceId)
          break
        } else if (status.status === 'failed') {
          break
        }

        attempts++
        await new Promise(resolve => setTimeout(resolve, 1000))
      } catch (error) {
        console.error('Error polling analysis status:', error)
        attempts++
        await new Promise(resolve => setTimeout(resolve, 2000))
      }
    }
  }

  async function fetchFaultHistory(deviceId, limit = 10) {
    try {
      const response = await axios.get(
        `${API_BASE}/api/v3/fault/history/${deviceId}?limit=${limit}`
      )
      faultAnalysis.value.history = response.data.history || []
      
      if (faultAnalysis.value.history.length > 0) {
        faultAnalysis.value.result = faultAnalysis.value.history[0]
      }
      
      return faultAnalysis.value.history
    } catch (error) {
      console.error('Failed to fetch fault history:', error)
      return []
    }
  }

  function handleFaultAnalysisComplete(data) {
    if (data.device_id === faultAnalysis.value.deviceId) {
      faultAnalysis.value.status = 'completed'
      faultAnalysis.value.progress = 100
      faultAnalysis.value.result = data.result
      faultAnalysis.value.history.unshift(data.result)
      if (faultAnalysis.value.history.length > 10) {
        faultAnalysis.value.history.pop()
      }
    }
  }

  function closeFaultAnalysis() {
    faultAnalysis.value = {
      active: false,
      deviceId: null,
      status: null,
      progress: 0,
      result: null,
      history: [],
      error: null
    }
  }

  return {
    devices,
    selectedDevice,
    spectrumData,
    anomalyData,
    vibrationData,
    stats,
    connectionStatus,
    deviceStatusMap,
    topologyData,
    topologyLoading,
    topologyProgress,
    topologyError,
    faultAnalysis,
    fetchDevices,
    fetchDeviceData,
    fetchTopologyData,
    connectWebSocket,
    disconnectWebSocket,
    clearTopologyData,
    triggerFaultTraceback,
    fetchFaultHistory,
    handleFaultAnalysisComplete,
    closeFaultAnalysis
  }
})
