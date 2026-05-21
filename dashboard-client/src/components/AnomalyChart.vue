<template>
  <div class="anomaly-panel">
    <div class="panel-header">
      <h3>异常度趋势</h3>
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

  if (store.anomalyData.length === 0) {
    chart.setOption({
      backgroundColor: 'transparent',
      title: {
        text: store.selectedDevice ? '暂无异常数据' : '请选择设备',
        left: 'center',
        top: 'center',
        textStyle: { color: '#666', fontSize: 14 }
      }
    })
    return
  }

  const data = store.anomalyData.slice(0, 100).reverse()
  const times = data.map(d => {
    const date = new Date(d.timestamp * 1000)
    return date.toLocaleTimeString()
  })
  const scores = data.map(d => d.score * 100)
  const levels = data.map(d => d.level)

  const warningLine = new Array(times.length).fill(40)
  const criticalLine = new Array(times.length).fill(70)

  const option = {
    backgroundColor: 'transparent',
    tooltip: {
      trigger: 'axis',
      formatter: function(params) {
        const idx = params[0].dataIndex
        const level = levels[idx]
        let levelColor = '#2ed573'
        let levelText = '正常'
        if (level === 'warning') {
          levelColor = '#ffa502'
          levelText = '预警'
        } else if (level === 'critical') {
          levelColor = '#ff4757'
          levelText = '异常'
        }
        return `
          ${times[idx]}<br/>
          异常度: <span style="color:${levelColor}">${params[0].value.toFixed(1)}%</span><br/>
          等级: <span style="color:${levelColor}">${levelText}</span>
        `
      }
    },
    grid: {
      left: '10%',
      right: '5%',
      top: '10%',
      bottom: '15%'
    },
    xAxis: {
      type: 'category',
      data: times,
      axisLabel: {
        color: '#888',
        fontSize: 10,
        rotate: 45,
        interval: Math.floor(times.length / 10)
      },
      axisLine: { lineStyle: { color: '#333' } }
    },
    yAxis: {
      type: 'value',
      name: '异常度 (%)',
      max: 100,
      min: 0,
      nameTextStyle: { color: '#888', fontSize: 10 },
      axisLabel: {
        color: '#888',
        fontSize: 10
      },
      axisLine: { lineStyle: { color: '#333' } },
      splitLine: { lineStyle: { color: '#222' } }
    },
    visualMap: {
      show: false,
      pieces: [
        { gt: 70, color: '#ff4757' },
        { gt: 40, lte: 70, color: '#ffa502' },
        { lte: 40, color: '#2ed573' }
      ]
    },
    series: [
      {
        name: '预警线',
        type: 'line',
        data: warningLine,
        lineStyle: { type: 'dashed', color: '#ffa502', width: 1 },
        symbol: 'none',
        z: 1
      },
      {
        name: '异常线',
        type: 'line',
        data: criticalLine,
        lineStyle: { type: 'dashed', color: '#ff4757', width: 1 },
        symbol: 'none',
        z: 1
      },
      {
        name: '异常度',
        type: 'line',
        data: scores,
        smooth: true,
        lineStyle: { width: 2 },
        symbol: 'circle',
        symbolSize: 6,
        itemStyle: {
          borderRadius: [4, 4, 0, 0]
        },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(0, 212, 255, 0.4)' },
            { offset: 1, color: 'rgba(0, 212, 255, 0)' }
          ])
        },
        z: 2
      }
    ]
  }

  chart.setOption(option)
}

watch([() => store.anomalyData, () => store.selectedDevice], () => {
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
.anomaly-panel {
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
