<template>
  <div class="device-list-panel">
    <div class="panel-header">
      <h3>设备列表</h3>
      <span class="device-count">{{ store.devices.length }}</span>
    </div>
    <div class="device-list">
      <div
        v-for="device in sortedDevices"
        :key="device.device_id"
        class="device-item"
        :class="{ active: store.selectedDevice === device.device_id, [device.status]: true }"
        @click="$emit('select', device.device_id)"
      >
        <div class="device-status-dot" :class="device.status"></div>
        <div class="device-info">
          <div class="device-name">{{ device.name || device.device_id }}</div>
          <div class="device-type">{{ device.type }}</div>
        </div>
        <div class="device-score" v-if="device.last_anomaly_score !== undefined">
          {{ (device.last_anomaly_score * 100).toFixed(1) }}%
        </div>
      </div>
      <div v-if="store.devices.length === 0" class="empty-state">
        暂无设备数据
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useMonitoringStore } from '../stores/monitoring'

defineEmits(['select'])

const store = useMonitoringStore()

const sortedDevices = computed(() => {
  const statusOrder = { critical: 0, warning: 1, online: 2, offline: 3 }
  return [...store.devices].sort((a, b) => {
    return (statusOrder[a.status] || 99) - (statusOrder[b.status] || 99)
  })
})
</script>

<style scoped>
.device-list-panel {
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
  padding: 15px 20px;
  border-bottom: 1px solid var(--border-color);
  background: rgba(0, 212, 255, 0.05);
}

.panel-header h3 {
  font-size: 16px;
  color: var(--primary-color);
  font-weight: 600;
}

.device-count {
  background: var(--primary-color);
  color: var(--bg-dark);
  padding: 2px 10px;
  border-radius: 12px;
  font-size: 12px;
  font-weight: 700;
}

.device-list {
  flex: 1;
  overflow-y: auto;
  padding: 10px;
}

.device-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 15px;
  margin-bottom: 8px;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.2s ease;
  background: rgba(255, 255, 255, 0.02);
  border: 1px solid transparent;
}

.device-item:hover {
  background: rgba(0, 212, 255, 0.1);
  border-color: var(--border-color);
}

.device-item.active {
  background: rgba(0, 212, 255, 0.2);
  border-color: var(--primary-color);
}

.device-item.critical {
  background: rgba(255, 71, 87, 0.1);
}

.device-item.warning {
  background: rgba(255, 165, 2, 0.1);
}

.device-status-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  flex-shrink: 0;
}

.device-status-dot.online {
  background: var(--success-color);
  box-shadow: 0 0 8px var(--success-color);
}

.device-status-dot.warning {
  background: var(--warning-color);
  box-shadow: 0 0 8px var(--warning-color);
}

.device-status-dot.critical {
  background: var(--danger-color);
  box-shadow: 0 0 8px var(--danger-color);
  animation: blink 1s ease-in-out infinite;
}

@keyframes blink {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.4; }
}

.device-status-dot.offline {
  background: #666;
}

.device-info {
  flex: 1;
  min-width: 0;
}

.device-name {
  font-size: 13px;
  font-weight: 500;
  color: var(--text-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.device-type {
  font-size: 11px;
  color: var(--text-secondary);
  margin-top: 2px;
}

.device-score {
  font-size: 12px;
  font-weight: 600;
  font-family: 'Consolas', monospace;
  color: var(--warning-color);
}

.empty-state {
  text-align: center;
  padding: 40px 20px;
  color: var(--text-secondary);
  font-size: 13px;
}
</style>
