<template>
  <div class="spectrum-panel">
    <div class="panel-header">
      <h3>实时频谱分析</h3>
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
  if (!chart) return

  if (!store.selectedDevice || store.spectrumData.length === 0) {
    chart.setOption({
      backgroundColor: 'transparent',
      title: {
        text: store.selectedDevice ? '加载中...' : '请选择设备',
        left: 'center',
        top: 'center',
        textStyle: { color: '#666', fontSize: 14 }
      }
    })
    return
  }

  const latest = store.spectrumData[0]
  const frequencies = latest.frequencies || []
  const xMag = latest.x_magnitude || []
  const yMag = latest.y_magnitude || []
  const zMag = latest.z_magnitude || []
  const combined = latest.combined_magnitude || []

  const option = {
    backgroundColor: 'transparent',
    tooltip: {
      trigger: 'axis',
      axisPointer: {
        type: 'cross',
        label: { backgroundColor: '#6a7985' }
      }
    },
    legend: {
      data: ['X轴', 'Y轴', 'Z轴', '合成'],
      textStyle: { color: '#888', fontSize: 11 },
      top: 5
    },
    grid: {
      left: '10%',
      right: '5%',
      top: '18%',
      bottom: '12%'
    },
    xAxis: {
      type: 'category',
      name: '频率 (Hz)',
      nameTextStyle: { color: '#888', fontSize: 10 },
      data: frequencies,
      axisLabel: {
        color: '#888',
        fontSize: 9,
        interval: Math.floor(frequencies.length / 8)
      },
      axisLine: { lineStyle: { color: '#333' } }
    },
    yAxis: {
      type: 'value',
      name: '幅值',
      nameTextStyle: { color: '#888', fontSize: 10 },
      axisLabel: {
        color: '#888',
        fontSize: 9
      },
      axisLine: { lineStyle: { color: '#333' } },
      splitLine: { lineStyle: { color: '#222' } }
    },
    series: [
      {
        name: 'X轴',
        type: 'line',
        data: xMag,
        smooth: true,
        lineStyle: { width: 1, color: '#00d4ff' },
        showSymbol: false,
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(0, 212, 255, 0.3)' },
            { offset: 1, color: 'rgba(0, 212, 255, 0)' }
          ])
        }
      },
      {
        name: 'Y轴',
        type: 'line',
        data: yMag,
        smooth: true,
        lineStyle: { width: 1, color: '#00ff88' },
        showSymbol: false,
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(0, 255, 136, 0.3)' },
            { offset: 1, color: 'rgba(0, 255, 136, 0)' }
          ])
        }
      },
      {
        name: 'Z轴',
        type: 'line',
        data: zMag,
        smooth: true,
        lineStyle: { width: 1, color: '#ffaa00' },
        showSymbol: false,
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(255, 170, 0, 0.3)' },
            { offset: 1, color: 'rgba(255, 170, 0, 0)' }
          ])
        }
      },
      {
        name: '合成',
        type: 'line',
        data: combined,
        smooth: true,
        lineStyle: { width: 2, color: '#ff4757' },
        showSymbol: false
      }
    ]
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
.spectrum-panel {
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
