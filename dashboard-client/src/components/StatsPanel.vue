<template>
  <div class="stats-panel">
    <div class="stat-item">
      <div class="stat-value total">{{ store.stats.totalDevices }}</div>
      <div class="stat-label">设备总数</div>
    </div>
    <div class="stat-item">
      <div class="stat-value online">{{ store.stats.onlineDevices }}</div>
      <div class="stat-label">在线设备</div>
    </div>
    <div class="stat-item">
      <div class="stat-value warning">{{ store.stats.warningDevices }}</div>
      <div class="stat-label">预警设备</div>
    </div>
    <div class="stat-item">
      <div class="stat-value critical">{{ store.stats.criticalDevices }}</div>
      <div class="stat-label">异常设备</div>
    </div>
  </div>
</template>

<script setup>
import { useMonitoringStore } from '../stores/monitoring'
const store = useMonitoringStore()
</script>

<style scoped>
.stats-panel {
  display: flex;
  gap: 30px;
}

.stat-item {
  text-align: center;
}

.stat-value {
  font-size: 28px;
  font-weight: 700;
  font-family: 'Consolas', monospace;
}

.stat-value.total {
  color: var(--primary-color);
}

.stat-value.online {
  color: var(--success-color);
}

.stat-value.warning {
  color: var(--warning-color);
}

.stat-value.critical {
  color: var(--danger-color);
}

.stat-label {
  font-size: 12px;
  color: var(--text-secondary);
  margin-top: 4px;
}
</style>
