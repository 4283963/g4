import { decode } from '@msgpack/msgpack'

self.onmessage = async function(e) {
  const { type, payload } = e.data

  switch (type) {
    case 'decodeMsgpack':
      try {
        const decoded = decode(new Uint8Array(payload))
        self.postMessage({ type: 'decoded', data: decoded })
      } catch (error) {
        self.postMessage({ type: 'error', error: error.message })
      }
      break

    case 'processTopologyData':
      try {
        const { devices, maxPoints, canvasWidth, canvasHeight } = payload
        const processed = processTopologyData(devices, maxPoints, canvasWidth, canvasHeight)
        self.postMessage({ type: 'processed', data: processed })
      } catch (error) {
        self.postMessage({ type: 'error', error: error.message })
      }
      break

    case 'downsampleData':
      try {
        const { data, targetPoints } = payload
        const downsampled = downsampleArray(data, targetPoints)
        self.postMessage({ type: 'downsampled', data: downsampled })
      } catch (error) {
        self.postMessage({ type: 'error', error: error.message })
      }
      break

    case 'processBatch':
      try {
        const { batch, batchIndex, totalBatches } = payload
        const processed = processBatch(batch, batchIndex, totalBatches)
        self.postMessage({ type: 'batchProcessed', data: processed, batchIndex })
      } catch (error) {
        self.postMessage({ type: 'error', error: error.message })
      }
      break
  }
}

function downsampleArray(data, targetPoints) {
  if (!data || data.length <= targetPoints) {
    return data || []
  }

  const result = []
  const factor = Math.ceil(data.length / targetPoints)

  for (let i = 0; i < data.length; i += factor) {
    let sum = 0
    let count = 0
    for (let j = i; j < Math.min(i + factor, data.length); j++) {
      sum += data[j]
      count++
    }
    result.push(sum / count)
  }

  return result
}

function processTopologyData(devices, maxPoints, canvasWidth, canvasHeight) {
  const cols = Math.ceil(Math.sqrt(devices.length))
  const rows = Math.ceil(devices.length / cols)
  const cellWidth = canvasWidth / (cols + 1)
  const cellHeight = canvasHeight / (rows + 1)

  const nodes = devices.map((device, index) => {
    const row = Math.floor(index / cols)
    const col = index % cols
    const x = cellWidth * (col + 1)
    const y = cellHeight * (row + 1)

    const score = device.anomaly_score || 0
    let color = '#2ed573'
    if (device.anomaly_level === 'critical' || score > 0.7) color = '#ff4757'
    else if (device.anomaly_level === 'warning' || score > 0.4) color = '#ffa502'

    const magnitude = device.combined_magnitude || device.x_magnitude || []
    const peakMag = magnitude.length > 0 ? Math.max(...magnitude) : 0

    return {
      id: device.device_id,
      name: device.device_info?.name || device.device_id,
      type: device.device_info?.type || 'unknown',
      x,
      y,
      value: score,
      peakMagnitude: peakMag,
      symbolSize: 30 + score * 40,
      itemStyle: {
        color,
        shadowBlur: score * 30,
        shadowColor: color
      }
    }
  })

  return {
    nodes,
    totalDevices: devices.length,
    cols,
    rows
  }
}

function processBatch(batch, batchIndex, totalBatches) {
  const processed = batch.map(device => {
    const score = device.anomaly_score || 0
    let color = '#2ed573'
    if (device.anomaly_level === 'critical' || score > 0.7) color = '#ff4757'
    else if (device.anomaly_level === 'warning' || score > 0.4) color = '#ffa502'

    return {
      id: device.device_id,
      name: device.device_info?.name || device.device_id,
      type: device.device_info?.type || 'unknown',
      score,
      color,
      anomalyLevel: device.anomaly_level || 'normal',
      frequencies: device.frequencies || [],
      combinedMagnitude: device.combined_magnitude || []
    }
  })

  return {
    devices: processed,
    batchIndex,
    totalBatches,
    progress: ((batchIndex + 1) / totalBatches) * 100
  }
}
