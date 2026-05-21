<template>
  <div class="dashboard">
    <header class="dashboard-header">
      <div class="title-section">
        <h1 class="main-title">
          <span class="icon">⚙️</span>
          大型旋转机械健康监测系统
        </h1>
        <p class="subtitle">Industrial Rotating Machinery Health Monitoring System</p>
      </div>
      <div class="header-stats">
        <StatsPanel />
      </div>
      <div class="connection-status" :class="store.connectionStatus">
        <span class="status-dot"></span>
        {{ statusText }}
      </div>
    </header>

    <main class="dashboard-main">
      <aside class="left-panel">
        <DeviceList @select="handleDeviceSelect" />
      </aside>

      <section class="center-panel">
        <div class="topology-section">
          <TopologyMap />
        </div>
        <div class="anomaly-section">
          <AnomalyChart />
        </div>
      </section>

      <aside class="right-panel">
        <div class="waterfall-section">
          <WaterfallChart />
        </div>
        <div class="spectrum-section">
          <SpectrumChart />
        </div>
      </aside>
    </main>

    <FaultTracebackModal />
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useMonitoringStore } from '../stores/monitoring'
import StatsPanel from './StatsPanel.vue'
import DeviceList from './DeviceList.vue'
import TopologyMap from './TopologyMap.vue'
import WaterfallChart from './WaterfallChart.vue'
import SpectrumChart from './SpectrumChart.vue'
import AnomalyChart from './AnomalyChart.vue'
import FaultTracebackModal from './FaultTracebackModal.vue'

const store = useMonitoringStore()
const viewMode = ref('normal')
let topologyRefreshInterval = null

const statusText = computed(() => {
  const map = {
    connected: '实时连接',
    disconnected: '已断开',
    error: '连接错误'
  }
  return map[store.connectionStatus] || store.connectionStatus
})

function handleDeviceSelect(deviceId) {
  store.fetchDeviceData(deviceId)
}

function switchViewMode(mode) {
  viewMode.value = mode
  
  if (mode === 'global') {
    store.fetchTopologyData({
      maxPoints: 150,
      maxDevices: 10000,
      useBinary: true,
      useBatches: true,
      batchSize: 200
    })
    
    topologyRefreshInterval = setInterval(() => {
      store.fetchTopologyData({
        maxPoints: 150,
        maxDevices: 10000,
        useBinary: true,
        useBatches: false
      })
    }, 60000)
  } else {
    if (topologyRefreshInterval) {
      clearInterval(topologyRefreshInterval)
      topologyRefreshInterval = null
    }
    store.clearTopologyData()
  }
}

onMounted(() => {
  setInterval(() => {
    store.fetchDevices()
  }, 30000)
  
  setTimeout(() => {
    switchViewMode('global')
  }, 1000)
})

onUnmounted(() => {
  if (topologyRefreshInterval) {
    clearInterval(topologyRefreshInterval)
  }
})
</script>

<style scoped>
.dashboard {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  background: linear-gradient(135deg, #0a0e1a 0%, #1a1f3a 100%);
}

.dashboard-header {
  height: 80px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 30px;
  background: rgba(16, 26, 46, 0.9);
  border-bottom: 1px solid var(--border-color);
  box-shadow: 0 2px 20px rgba(0, 212, 255, 0.1);
}

.title-section {
  flex: 1;
}

.main-title {
  font-size: 24px;
  font-weight: 700;
  color: var(--primary-color);
  display: flex;
  align-items: center;
  gap: 12px;
  letter-spacing: 2px;
}

.main-title .icon {
  font-size: 28px;
  animation: rotate 10s linear infinite;
}

@keyframes rotate {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

.subtitle {
  font-size: 12px;
  color: var(--text-secondary);
  margin-top: 4px;
  letter-spacing: 1px;
}

.header-stats {
  flex: 1;
  display: flex;
  justify-content: center;
}

.connection-status {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 16px;
  border-radius: 20px;
  font-size: 13px;
  background: rgba(255, 255, 255, 0.05);
}

.connection-status.connected {
  color: var(--success-color);
}

.connection-status.disconnected {
  color: var(--text-secondary);
}

.connection-status.error {
  color: var(--danger-color);
}

.status-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: currentColor;
  animation: pulse 2s ease-in-out infinite;
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.4; }
}

.dashboard-main {
  flex: 1;
  display: grid;
  grid-template-columns: 300px 1fr 450px;
  gap: 15px;
  padding: 15px;
  overflow: hidden;
}

.left-panel,
.right-panel {
  display: flex;
  flex-direction: column;
  gap: 15px;
  overflow: hidden;
}

.center-panel {
  display: flex;
  flex-direction: column;
  gap: 15px;
  overflow: hidden;
}

.topology-section {
  flex: 2;
  min-height: 0;
}

.anomaly-section {
  flex: 1;
  min-height: 0;
}

.waterfall-section,
.spectrum-section {
  flex: 1;
  min-height: 0;
}
</style>
