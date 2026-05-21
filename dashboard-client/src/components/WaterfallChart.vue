<template>
  <div class="waterfall-panel">
    <div class="panel-header">
      <h3>频域瀑布图</h3>
      <span v-if="store.selectedDevice" class="device-tag">{{ store.selectedDevice }}</span>
    </div>
    <div ref="chartRef" class="chart-container"></div>
  </div>
</template>

<script setup>
import { ref, onMounted, watch, onUnmounted } from 'vue'
import * as echarts from 'echarts'
import { useMonitoringStore } from '../stores/monitoring'

const store = useMonitoringStore()
const chartRef = ref(null)
let chart = null

function initChart() {
  if (!chartRef.value) return
  chart = echarts.init(chartRef.value, 'dark')
  updateChart()
}

function updateChart() {
  if (!chart || store.spectrumData.length === 0) {
    if (chart) {
      chart.setOption({
        backgroundColor: 'transparent',
        title: {
          text: store.selectedDevice ? '加载中...' : '请选择设备',
          left: 'center',
          top: 'center',
          textStyle: { color: '#666', fontSize: 14 }
        }
      })
    }
    return
  }

  const data = store.spectrumData.slice(0, 30).reverse()
  
  const freqCount = data[0]?.frequencies?.length || 100
  const maxFreq = data[0]?.frequencies?.[freqCount - 1] || 500
  
  const heatmapData = []
  let maxMagnitude = 0

  data.forEach((spectrum, timeIdx) => {
    const magnitudes = spectrum.combined_magnitude || spectrum.x_magnitude || []
    magnitudes.forEach((mag, freqIdx) => {
      if (mag > maxMagnitude) maxMagnitude = mag
      heatmapData.push([freqIdx, timeIdx, mag])
    })
  })

  const freqLabels = []
  const step = Math.max(1, Math.floor(freqCount / 10))
  for (let i = 0; i < freqCount; i += step) {
    const freq = (i / freqCount) * maxFreq
    freqLabels.push({ value: i, label: freq.toFixed(0) + 'Hz' })
  }

  const timeLabels = []
  data.forEach((spectrum, idx) => {
    const time = new Date(spectrum.timestamp * 1000)
    timeLabels.push({ value: idx, label: time.toLocaleTimeString() })
  })

  const option = {
    backgroundColor: 'transparent',
    tooltip: {
      position: 'top',
      formatter: function(params) {
        const freq = (params.value[0] / freqCount) * maxFreq
        return `频率: ${freq.toFixed(1)}Hz<br/>幅值: ${params.value[2].toFixed(2)}`
      }
    },
    grid: {
      left: '15%',
      right: '10%',
      top: '10%',
      bottom: '15%'
    },
    xAxis: {
      type: 'category',
      data: freqLabels.map(f => f.label),
      axisLabel: {
        color: '#888',
        fontSize: 10,
        rotate: 45
      },
      axisLine: { lineStyle: { color: '#333' } }
    },
    yAxis: {
      type: 'category',
      data: timeLabels.map(t => t.label),
      axisLabel: {
        color: '#888',
        fontSize: 10
      },
      axisLine: { lineStyle: { color: '#333' } }
    },
    visualMap: {
      min: 0,
      max: maxMagnitude || 1,
      calculable: true,
      orient: 'horizontal',
      left: 'center',
      bottom: '0%',
      inRange: {
        color: ['#000033', '#0066ff', '#00d4ff', '#ffff00', '#ff6600', '#ff0000']
      },
      textStyle: { color: '#888' },
      height: 20
    },
    series: [{
      type: 'heatmap',
      data: heatmapData,
      label: { show: false },
      emphasis: {
        itemStyle: {
          shadowBlur: 10,
          shadowColor: 'rgba(0, 0, 0, 0.5)'
        }
      }
    }]
  }

  chart.setOption(option)
}

watch([() => store.spectrumData, () => store.selectedDevice], () => {
  updateChart()
}, { deep: true })

onMounted(() => {
  initChart()
  window.addEventListener('resize', () => chart?.resize())
})

onUnmounted(() => {
  chart?.dispose()
  window.removeEventListener('resize', () => chart?.resize())
})
</script>

<style scoped>
.waterfall-panel {
  height: 100%;
  background: var(--bg-panel);
  border: 1px solid var(--border-color);
  border-radius: 8px;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.panel-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 20px;
  border-bottom: 1px solid var(--border-color);
  background: rgba(0, 212, 255, 0.05);
}

.panel-header h3 {
  font-size: 16px;
  color: var(--primary-color);
  font-weight: 600;
}

.device-tag {
  background: rgba(0, 212, 255, 0.2);
  color: var(--primary-color);
  padding: 4px 10px;
  border-radius: 4px;
  font-size: 11px;
  font-family: 'Consolas', monospace;
}

.chart-container {
  flex: 1;
  min-height: 0;
}
</style>
