<template>
  <div class="topology-panel">
    <div class="panel-header">
      <h3>热力时空拓扑图</h3>
      <div class="header-controls">
        <div class="view-toggle">
          <button 
            :class="{ active: viewMode === 'global' }"
            @click="switchViewMode('global')"
          >
            全局视图
          </button>
          <button 
            :class="{ active: viewMode === 'regional' }"
            @click="switchViewMode('regional')"
          >
            区域视图
          </button>
        </div>
        <div class="legend">
          <span class="legend-item"><span class="dot normal"></span>正常</span>
          <span class="legend-item"><span class="dot warning"></span>预警</span>
          <span class="legend-item"><span class="dot critical"></span>异常</span>
        </div>
      </div>
    </div>
    
    <div class="loading-overlay" v-if="store.topologyLoading">
      <div class="loading-content">
        <div class="spinner"></div>
        <div class="loading-text">
          加载中... {{ store.topologyProgress.toFixed(0) }}%
        </div>
        <div class="progress-bar">
          <div class="progress-fill" :style="{ width: store.topologyProgress + '%' }"></div>
        </div>
        <div class="loading-hint">
          正在加载 {{ store.topologyData.length }} / {{ estimatedTotal }} 个设备
        </div>
      </div>
    </div>

    <div class="error-overlay" v-if="store.topologyError">
      <div class="error-content">
        <div class="error-icon">⚠️</div>
        <div class="error-text">加载失败: {{ store.topologyError }}</div>
        <button class="retry-btn" @click="retryLoad">重新加载</button>
      </div>
    </div>

    <div 
      ref="chartRef" 
      class="chart-container" 
      v-show="!store.topologyLoading && !store.topologyError"
      @click.self="hideContextMenu"
    ></div>

    <Teleport to="body">
      <Transition name="context-menu">
        <div 
          v-if="contextMenu.show" 
          class="context-menu"
          :style="{ left: contextMenu.x + 'px', top: contextMenu.y + 'px' }"
          @click.stop
        >
          <div class="context-menu-header">
            <span class="device-id">{{ contextMenu.deviceId }}</span>
          </div>
          <div class="context-menu-item" @click="viewDeviceDetails">
            <span class="menu-icon">📊</span>
            <span>查看详细数据</span>
          </div>
          <div class="context-menu-item danger" @click="triggerFaultTraceback">
            <span class="menu-icon">🔍</span>
            <span>故障溯源切片</span>
          </div>
          <div class="context-menu-footer" @click="hideContextMenu">
            点击空白处关闭
          </div>
        </div>
      </Transition>
    </Teleport>
    
    <div class="bottom-stats" v-if="!store.topologyLoading && !store.topologyError">
      <div class="stat-item">
        <span class="stat-label">设备总数:</span>
        <span class="stat-value">{{ store.stats.totalDevices }}</span>
      </div>
      <div class="stat-item">
        <span class="stat-label">正常:</span>
        <span class="stat-value normal">{{ store.stats.onlineDevices }}</span>
      </div>
      <div class="stat-item">
        <span class="stat-label">预警:</span>
        <span class="stat-value warning">{{ store.stats.warningDevices }}</span>
      </div>
      <div class="stat-item">
        <span class="stat-label">异常:</span>
        <span class="stat-value critical">{{ store.stats.criticalDevices }}</span>
      </div>
      <div class="stat-item">
        <span class="stat-label">渲染模式:</span>
        <span class="stat-value">{{ renderMode }}</span>
      </div>
    </div>
  </div>
</template>

<script setup>import { ref, onMounted, watch, onUnmounted, computed } from 'vue';
import * as echarts from 'echarts';
import { useMonitoringStore } from '../stores/monitoring';
const store = useMonitoringStore();
const chartRef = ref(null);
let chart = null;
let animationFrameId = null;
let currentRenderIndex = 0;
let renderBatchSize = 50;
const viewMode = ref('global');
const estimatedTotal = computed(() => {
 if (store.topologyProgress > 0) {
 return Math.ceil(store.topologyData.length / (store.topologyProgress / 100));
 }
 return 10000;
});
const renderMode = computed(() => {
 const count = store.topologyData.length;
 if (count > 5000)
 return 'WebGL 加速';
 if (count > 1000)
 return 'Canvas 优化';
 return '标准 Canvas';
});
function initChart() {
 if (!chartRef.value)
 return;
 chart = echarts.init(chartRef.value, 'dark', {
 renderer: 'canvas',
 useDirtyRect: true,
 useCoarsePointer: true
 });
 chart.on('click', handleChartClick);
}
function handleChartClick(params) {
  if (params.data && params.data.id) {
    store.fetchDeviceData(params.data.id);
    showContextMenu(params.data.id, params.event.offsetX, params.event.offsetY);
  }
}

const contextMenu = ref({
  show: false,
  deviceId: null,
  x: 0,
  y: 0
});

function showContextMenu(deviceId, x, y) {
  contextMenu.value = {
    show: true,
    deviceId,
    x,
    y
  };
}

function hideContextMenu() {
  contextMenu.value.show = false;
}

function triggerFaultTraceback() {
  if (contextMenu.value.deviceId) {
    store.triggerFaultTraceback(contextMenu.value.deviceId);
    hideContextMenu();
  }
}

function viewDeviceDetails() {
  if (contextMenu.value.deviceId) {
    store.fetchDeviceData(contextMenu.value.deviceId);
    hideContextMenu();
  }
}
function switchViewMode(mode) {
 viewMode.value = mode;
 updateChart();
}
function retryLoad() {
 store.fetchTopologyData({
 maxPoints: viewMode.value === 'global' ? 100 : 200,
 useBinary: true,
 useBatches: store.stats.totalDevices > 2000
 });
}
function generateEChartsOption() {
 const data = store.topologyData;
 if (data.length === 0) {
 return {
 backgroundColor: 'transparent',
 title: {
 text: '暂无数据',
 left: 'center',
 top: 'center',
 textStyle: { color: '#666', fontSize: 14 }
 }
 };
 }
 const cols = Math.ceil(Math.sqrt(data.length));
 const rows = Math.ceil(data.length / cols);
 const chartWidth = chartRef.value?.clientWidth || 800;
 const chartHeight = chartRef.value?.clientHeight || 600;
 const cellWidth = chartWidth / (cols + 1);
 const cellHeight = chartHeight / (rows + 1);
 const nodes = [];
 const links = [];
 const effectNodes = [];
 for (let i = 0; i < data.length; i++) {
 const device = data[i];
 const row = Math.floor(i / cols);
 const col = i % cols;
 const x = cellWidth * (col + 1);
 const y = cellHeight * (row + 1);
 const score = device.anomaly_score || 0;
 let color = '#2ed573';
 if (device.anomaly_level === 'critical' || score > 0.7)
 color = '#ff4757';
 else if (device.anomaly_level === 'warning' || score > 0.4)
 color = '#ffa502';
 const magnitude = device.combined_magnitude || device.x_magnitude || [];
 const peakMag = magnitude.length > 0 ? Math.max(...magnitude) : 0;
 const symbolSize = Math.max(15, Math.min(50, 20 + score * 40));
 nodes.push({
 id: device.device_id,
 name: device.device_info?.name || device.device_id,
 x,
 y,
 value: score,
 peakMag,
 symbolSize: symbolSize * 0.6,
 itemStyle: {
 color: color,
 borderWidth: 0
 },
 label: {
 show: data.length < 200,
 formatter: device.device_info?.name?.substring(0, 6) || device.device_id.substring(0, 6),
 position: 'bottom',
 fontSize: 9,
 color: 'rgba(255,255,255,0.7)'
 }
 });
 if (score > 0.4) {
 effectNodes.push({
 value: [x, y, score],
 symbolSize: symbolSize,
 itemStyle: {
 color: color,
 shadowBlur: score * 20,
 shadowColor: color
 }
 });
 }
 if (i < data.length - 1 && col < cols - 1) {
 links.push({
 source: device.device_id,
 target: data[i + 1].device_id,
 lineStyle: {
 color: 'rgba(0, 212, 255, 0.1)',
 width: 0.5,
 curveness: 0.1
 }
 });
 }
 }
 const option = {
 backgroundColor: 'transparent',
 tooltip: {
 trigger: 'item',
 backgroundColor: 'rgba(10, 14, 26, 0.95)',
 borderColor: 'rgba(0, 212, 255, 0.5)',
 borderWidth: 1,
 textStyle: { color: '#fff' },
 formatter: function (params) {
 if (!params.data || !params.data.id)
 return '';
 const device = data.find(d => d.device_id === params.data.id);
 if (!device)
 return '';
 const score = (device.anomaly_score || 0) * 100;
 const level = device.anomaly_level || 'normal';
 const levelText = { normal: '正常', warning: '预警', critical: '异常' }[level];
 const levelColor = { normal: '#2ed573', warning: '#ffa502', critical: '#ff4757' }[level];
 return `
 <div style="padding: 8px; min-width: 180px;">
 <div style="font-weight: bold; margin-bottom: 8px; font-size: 14px;">${device.device_info?.name || device.device_id}</div>
 <div style="display: grid; gap: 4px;">
 <div>类型: <span style="color: #00d4ff">${device.device_info?.type || '未知'}</span></div>
 <div>状态: <span style="color: ${levelColor}">${levelText}</span></div>
 <div>异常度: <span style="color: ${levelColor}; font-weight: bold;">${score.toFixed(1)}%</span></div>
 <div>峰值幅值: <span style="color: #00d4ff">${params.data.peakMag?.toFixed(2) || 'N/A'}</span></div>
 </div>
 </div>
 `;
 }
 },
 series: [
 {
 type: 'graph',
 layout: 'none',
 data: nodes,
 links: data.length < 500 ? links : [],
 roam: true,
 draggable: false,
 focusNodeAdjacency: true,
 emphasis: {
 focus: 'self',
 itemStyle: {
 borderWidth: 2,
 borderColor: '#fff',
 shadowBlur: 20
 },
 label: {
 show: true,
 fontSize: 11
 }
 },
 lineStyle: {
 opacity: 0
 }
 },
 {
 type: 'effectScatter',
 coordinateSystem: 'none',
 data: effectNodes,
 rippleEffect: {
 brushType: 'stroke',
 scale: 3,
 period: 4
 },
 zlevel: 1
 }
 ]
 };
 return option;
}
function updateChart() {
 if (!chart)
 return;
 if (store.topologyData.length === 0) {
 chart.setOption({
 backgroundColor: 'transparent',
 title: {
 text: store.topologyLoading ? '加载中...' : '暂无数据',
 left: 'center',
 top: 'center',
 textStyle: { color: '#666', fontSize: 14 }
 }
 });
 return;
 }
 if (store.topologyData.length > 2000) {
 updateChartProgressive();
 }
 else {
 const option = generateEChartsOption();
 chart.setOption(option, true);
 }
}
function updateChartProgressive() {
 if (animationFrameId) {
 cancelAnimationFrame(animationFrameId);
 }
 currentRenderIndex = 0;
 const data = store.topologyData;
 const total = data.length;
 renderBatchSize = Math.min(100, Math.max(20, Math.floor(total / 50)));
 const cols = Math.ceil(Math.sqrt(total));
 const rows = Math.ceil(total / cols);
 const chartWidth = chartRef.value?.clientWidth || 800;
 const chartHeight = chartRef.value?.clientHeight || 600;
 const cellWidth = chartWidth / (cols + 1);
 const cellHeight = chartHeight / (rows + 1);
 const allNodes = [];
 const allEffectNodes = [];
 for (let i = 0; i < total; i++) {
 const device = data[i];
 const row = Math.floor(i / cols);
 const col = i % cols;
 const x = cellWidth * (col + 1);
 const y = cellHeight * (row + 1);
 const score = device.anomaly_score || 0;
 let color = '#2ed573';
 if (device.anomaly_level === 'critical' || score > 0.7)
 color = '#ff4757';
 else if (device.anomaly_level === 'warning' || score > 0.4)
 color = '#ffa502';
 const magnitude = device.combined_magnitude || device.x_magnitude || [];
 const peakMag = magnitude.length > 0 ? Math.max(...magnitude) : 0;
 allNodes.push({
 id: device.device_id,
 name: device.device_info?.name || device.device_id,
 x,
 y,
 value: score,
 peakMag,
 symbolSize: Math.max(10, Math.min(40, 15 + score * 30)),
 itemStyle: { color },
 label: { show: false }
 });
 if (score > 0.5) {
 allEffectNodes.push({
 value: [x, y, score],
 symbolSize: 25 + score * 20,
 itemStyle: { color, shadowBlur: score * 15, shadowColor: color }
 });
 }
 }
 function renderNextBatch() {
 if (currentRenderIndex >= total)
 return;
 const end = Math.min(currentRenderIndex + renderBatchSize, total);
 const batchNodes = allNodes.slice(currentRenderIndex, end);
 const batchEffectNodes = allEffectNodes.filter((_, i) => i >= currentRenderIndex && i < end);
 if (currentRenderIndex === 0) {
 chart.setOption({
 backgroundColor: 'transparent',
 tooltip: {
 trigger: 'item',
 backgroundColor: 'rgba(10, 14, 26, 0.95)',
 borderColor: 'rgba(0, 212, 255, 0.5)',
 borderWidth: 1,
 textStyle: { color: '#fff' }
 },
 series: [
 {
 type: 'graph',
 layout: 'none',
 data: batchNodes,
 links: [],
 roam: true,
 draggable: false,
 lineStyle: { opacity: 0 }
 },
 {
 type: 'effectScatter',
 coordinateSystem: 'none',
 data: batchEffectNodes,
 rippleEffect: { brushType: 'stroke', scale: 2, period: 5 },
 zlevel: 1
 }
 ]
 }, true);
 }
 else {
 chart.setOption({
 series: [
 { data: allNodes.slice(0, end) },
 { data: allEffectNodes.slice(0, Math.floor(end * 0.3)) }
 ]
 });
 }
 currentRenderIndex = end;
 if (currentRenderIndex < total) {
 animationFrameId = requestAnimationFrame(renderNextBatch);
 }
 }
 renderNextBatch();
}
watch([() => store.topologyData, () => store.topologyLoading], () => {
 if (!store.topologyLoading) {
 updateChart();
 }
}, { deep: true });
onMounted(() => {
 initChart();
 window.addEventListener('resize', handleResize);
});
function handleResize() {
 chart?.resize();
 if (!store.topologyLoading && store.topologyData.length > 0) {
 updateChart();
 }
}
onUnmounted(() => {
 if (animationFrameId) {
 cancelAnimationFrame(animationFrameId);
 }
 chart?.dispose();
 window.removeEventListener('resize', handleResize);
});
</script>

<style scoped>
.topology-panel {
  height: 100%;
  background: var(--bg-panel);
  border: 1px solid var(--border-color);
  border-radius: 8px;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  position: relative;
}

.panel-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 20px;
  border-bottom: 1px solid var(--border-color);
  background: rgba(0, 212, 255, 0.05);
  flex-shrink: 0;
}

.panel-header h3 {
  font-size: 16px;
  color: var(--primary-color);
  font-weight: 600;
}

.header-controls {
  display: flex;
  align-items: center;
  gap: 20px;
}

.view-toggle {
  display: flex;
  background: rgba(255, 255, 255, 0.05);
  border-radius: 4px;
  overflow: hidden;
}

.view-toggle button {
  padding: 6px 12px;
  border: none;
  background: transparent;
  color: var(--text-secondary);
  font-size: 12px;
  cursor: pointer;
  transition: all 0.2s;
}

.view-toggle button:hover {
  background: rgba(255, 255, 255, 0.1);
}

.view-toggle button.active {
  background: var(--primary-color);
  color: var(--bg-dark);
  font-weight: 600;
}

.legend {
  display: flex;
  gap: 15px;
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--text-secondary);
}

.legend-item .dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}

.legend-item .dot.normal { background: var(--success-color); }
.legend-item .dot.warning { background: var(--warning-color); }
.legend-item .dot.critical { background: var(--danger-color); }

.chart-container {
  flex: 1;
  min-height: 0;
}

.loading-overlay,
.error-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(10, 14, 26, 0.9);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 10;
}

.loading-content,
.error-content {
  text-align: center;
}

.spinner {
  width: 50px;
  height: 50px;
  border: 3px solid rgba(0, 212, 255, 0.2);
  border-top-color: var(--primary-color);
  border-radius: 50%;
  animation: spin 1s linear infinite;
  margin: 0 auto 20px;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.loading-text {
  font-size: 16px;
  color: var(--primary-color);
  margin-bottom: 15px;
}

.progress-bar {
  width: 200px;
  height: 6px;
  background: rgba(255, 255, 255, 0.1);
  border-radius: 3px;
  overflow: hidden;
  margin: 0 auto 10px;
}

.progress-fill {
  height: 100%;
  background: linear-gradient(90deg, var(--primary-color), var(--secondary-color));
  transition: width 0.3s ease;
}

.loading-hint {
  font-size: 12px;
  color: var(--text-secondary);
}

.error-icon {
  font-size: 48px;
  margin-bottom: 15px;
}

.error-text {
  font-size: 14px;
  color: var(--danger-color);
  margin-bottom: 20px;
}

.retry-btn {
  padding: 8px 20px;
  background: var(--primary-color);
  color: var(--bg-dark);
  border: none;
  border-radius: 4px;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
}

.retry-btn:hover {
  background: #00b8e6;
}

.bottom-stats {
  display: flex;
  gap: 25px;
  padding: 10px 20px;
  background: rgba(0, 0, 0, 0.3);
  border-top: 1px solid var(--border-color);
  flex-shrink: 0;
}

.stat-item {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
}

.stat-label {
  color: var(--text-secondary);
}

.stat-value {
  font-weight: 600;
  font-family: 'Consolas', monospace;
}

.stat-value.normal { color: var(--success-color); }
.stat-value.warning { color: var(--warning-color); }
.stat-value.critical { color: var(--danger-color); }

.context-menu {
  position: fixed;
  background: rgba(10, 14, 26, 0.98);
  border: 1px solid var(--border-color);
  border-radius: 8px;
  min-width: 200px;
  z-index: 2000;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.5);
  backdrop-filter: blur(10px);
  overflow: hidden;
}

.context-menu-header {
  padding: 12px 16px;
  background: rgba(0, 212, 255, 0.1);
  border-bottom: 1px solid var(--border-color);
}

.context-menu-header .device-id {
  font-family: 'Consolas', monospace;
  font-size: 13px;
  color: var(--primary-color);
  font-weight: 600;
}

.context-menu-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 16px;
  cursor: pointer;
  transition: all 0.2s;
  font-size: 13px;
  color: var(--text-primary);
}

.context-menu-item:hover {
  background: rgba(0, 212, 255, 0.15);
}

.context-menu-item.danger:hover {
  background: rgba(255, 71, 87, 0.15);
}

.context-menu-item.danger .menu-icon {
  color: var(--danger-color);
}

.menu-icon {
  font-size: 16px;
  width: 20px;
  text-align: center;
}

.context-menu-footer {
  padding: 8px 16px;
  font-size: 11px;
  color: var(--text-secondary);
  text-align: center;
  border-top: 1px solid var(--border-color);
  background: rgba(0, 0, 0, 0.2);
}

.context-menu-enter-active,
.context-menu-leave-active {
  transition: all 0.2s ease;
}

.context-menu-enter-from,
.context-menu-leave-to {
  opacity: 0;
  transform: scale(0.95);
}
</style>
