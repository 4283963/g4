<template>
  <div class="app-container">
    <Dashboard />
  </div>
</template>

<script setup>
import { onMounted, onUnmounted } from 'vue'
import Dashboard from './components/Dashboard.vue'
import { useMonitoringStore } from './stores/monitoring'

const store = useMonitoringStore()

onMounted(() => {
  store.fetchDevices()
  store.connectWebSocket()
})

onUnmounted(() => {
  store.disconnectWebSocket()
})
</script>

<style scoped>
.app-container {
  width: 100%;
  height: 100%;
}
</style>
