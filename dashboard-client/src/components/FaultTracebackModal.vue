<template>
  <Teleport to="body">
    <Transition name="modal">
      <div v-if="store.faultAnalysis.active" class="fault-modal-overlay" @click.self="handleClose">
        <div class="fault-modal">
          <div class="modal-header">
            <div class="header-left">
              <span class="modal-icon">🔍</span>
              <h2>故障溯源分析</h2>
              <span class="device-tag">{{ store.faultAnalysis.deviceId }}</span>
            </div>
            <button class="close-btn" @click="handleClose">×</button>
          </div>

          <div class="modal-body">
            <div v-if="isProcessing" class="processing-state">
              <div class="spinner"></div>
              <div class="processing-text">{{ statusText }}</div>
              <div class="progress-bar">
                <div class="progress-fill" :style="{ width: store.faultAnalysis.progress + '%' }"></div>
              </div>
              <div class="progress-text">{{ store.faultAnalysis.progress.toFixed(0) }}%</div>
            </div>

            <div v-else-if="store.faultAnalysis.error" class="error-state">
              <div class="error-icon">⚠️</div>
              <div class="error-text">分析失败</div>
              <div class="error-message">{{ store.faultAnalysis.error }}</div>
              <button class="retry-btn" @click="retryAnalysis">重新分析</button>
            </div>

            <div v-else-if="store.faultAnalysis.result" class="result-container">
              <div class="result-summary">
                <div class="summary-card">
                  <div class="card-label">分析时长</div>
                  <div class="card-value">{{ analysisDuration }}</div>
                </div>
                <div class="summary-card">
                  <div class="card-label">采样数量</div>
                  <div class="card-value">{{ store.faultAnalysis.result.samples_analyzed }}</div>
                </div>
                <div class="summary-card">
                  <div class="card-label">RMS (X/Y/Z)</div>
                  <div class="card-value small">
                    {{ rmsValues }}
                  </div>
                </div>
                <div class="summary-card" :class="severityClass">
                  <div class="card-label">故障严重程度</div>
                  <div class="card-value">{{ severityText }}</div>
                </div>
              </div>

              <div class="charts-section">
                <div class="chart-panel">
                  <div class="chart-title">
                    <span>包络谱分析</span>
                    <span class="chart-hint">Envelope Spectrum</span>
                  </div>
                  <div ref="envelopeChartRef" class="chart-small"></div>
                </div>

                <div class="chart-panel">
                  <div class="chart-title">
                    <span>包络信号波形</span>
                    <span class="chart-hint">Envelope Signal</span>
                  </div>
                  <div ref="signalChartRef" class="chart-small"></div>
                </div>
              </div>

              <div class="fault-features-section">
                <div class="section-title">
                  <span>检测到的故障特征频率</span>
                  <span class="feature-count">{{ faultFeatures.length }} 个特征</span>
                </div>
                <div class="features-grid">
                  <div 
                    v-for="(feature, index) in faultFeatures.slice(0, 8)" 
                    :key="index"
                    class="feature-card"
                  >
                    <div class="feature-freq">{{ feature[0].toFixed(1) }} Hz</div>
                    <div class="feature-amp">幅值: {{ feature[1].toFixed(2) }}</div>
                    <div class="feature-bar">
                      <div 
                        class="feature-bar-fill" 
                        :style="{ width: (feature[1] / maxAmplitude * 100) + '%' }"
                      ></div>
                    </div>
                  </div>
                </div>
              </div>

              <div v-if="detectedFaults.length > 0" class="fault-diagnosis-section">
                <div class="section-title">
                  <span>智能故障诊断</span>
                </div>
                <div class="diagnosis-list">
                  <div 
                    v-for="(fault, index) in detectedFaults" 
                    :key="index"
                    class="diagnosis-item"
                  >
                    <div class="diagnosis-icon">
                      {{ getFaultIcon(fault.fault_type) }}
                    </div>
                    <div class="diagnosis-info">
                      <div class="diagnosis-type">{{ getFaultTypeName(fault.fault_type) }}</div>
                      <div class="diagnosis-detail">
                        频率: {{ fault.frequency.toFixed(1) }} Hz | 
                        置信度: {{ (fault.confidence * 100).toFixed(0) }}%
                      </div>
                    </div>
                    <div class="diagnosis-confidence">
                      <div class="confidence-ring">
                        <svg viewBox="0 0 36 36">
                          <circle cx="18" cy="18" r="16" fill="none" stroke="rgba(255,255,255,0.1)" stroke-width="3"/>
                          <circle 
                            cx="18" cy="18" r="16" fill="none" 
                            :stroke="getConfidenceColor(fault.confidence)" 
                            stroke-width="3"
                            stroke-linecap="round"
                            :stroke-dasharray="`${fault.confidence * 100} 100`"
                            transform="rotate(-90 18 18)"
                          />
                        </svg>
                      </div>
                    </div>
                  </div>
                </div>
              </div>

              <div v-if="store.faultAnalysis.history.length > 1" class="history-section">
                <div class="section-title">
                  <span>历史分析记录</span>
                </div>
                <div class="history-list">
                  <div 
                    v-for="(record, index) in store.faultAnalysis.history.slice(1, 6)" 
                    :key="index"
                    class="history-item"
                  >
                    <span class="history-time">{{ formatTime(record.timestamp) }}</span>
                    <span class="history-severity" :class="getSeverityClass(record.fault_diagnosis?.severity)">
                      {{ getSeverityText(record.fault_diagnosis?.severity) }}
                    </span>
                    <span class="history-faults">
                      {{ record.fault_diagnosis?.detected_faults?.length || 0 }} 个故障特征
                    </span>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <div class="modal-footer">
            <button class="btn-secondary" @click="handleClose">关闭</button>
            <button 
              v-if="!isProcessing" 
              class="btn-primary" 
              @click="retryAnalysis"
            >
              重新分析
            </button>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup>import { ref, computed, watch, onMounted, onUnmounted } from 'vue';
import * as echarts from 'echarts';
import { useMonitoringStore } from '../stores/monitoring';
const store = useMonitoringStore();
const envelopeChartRef = ref(null);
const signalChartRef = ref(null);
let envelopeChart = null;
let signalChart = null;
const isProcessing = computed(() => {
 return ['queued', 'processing'].includes(store.faultAnalysis.status);
});
const statusText = computed(() => {
 const map = {
 queued: '正在排队等待分析...',
 processing: '正在分析振动数据...',
 completed: '分析完成',
 failed: '分析失败'
 };
 return map[store.faultAnalysis.status] || '准备中...';
});
const analysisDuration = computed(() => {
 const mins = store.faultAnalysis.result?.analysis_duration_minutes || 5;
 return `${mins} 分钟`;
});
const rmsValues = computed(() => {
 const rms = store.faultAnalysis.result?.rms_values;
 if (!rms)
 return 'N/A';
 return `X:${rms.x?.toFixed(3) || 'N/A'} Y:${rms.y?.toFixed(3) || 'N/A'} Z:${rms.z?.toFixed(3) || 'N/A'}`;
});
const severityClass = computed(() => {
 const severity = store.faultAnalysis.result?.fault_diagnosis?.severity || 'low';
 return { severity, [`severity-${severity}`]: true };
});
const severityText = computed(() => {
 const severity = store.faultAnalysis.result?.fault_diagnosis?.severity || 'low';
 return { low: '低', medium: '中', high: '高' }[severity] || '未知';
});
const faultFeatures = computed(() => {
 return store.faultAnalysis.result?.fault_features || [];
});
const maxAmplitude = computed(() => {
 if (faultFeatures.value.length === 0)
 return 1;
 return Math.max(...faultFeatures.value.map(f => f[1]));
});
const detectedFaults = computed(() => {
 return store.faultAnalysis.result?.fault_diagnosis?.detected_faults || [];
});
function handleClose() {
 store.closeFaultAnalysis();
}
function retryAnalysis() {
 if (store.faultAnalysis.deviceId) {
 store.triggerFaultTraceback(store.faultAnalysis.deviceId);
 }
}
function formatTime(timestamp) {
 if (!timestamp)
 return '';
 return new Date(timestamp * 1000).toLocaleString();
}
function getFaultIcon(type) {
 const icons = {
 inner_race: '🔴',
 outer_race: '🔵',
 rolling_element: '⚪',
 cage: '🟡',
 unbalance: '⚖️',
 misalignment: '📐',
 unknown: '❓'
 };
 return icons[type] || '❓';
}
function getFaultTypeName(type) {
 const names = {
 inner_race: '内圈故障',
 outer_race: '外圈故障',
 rolling_element: '滚动体故障',
 cage: '保持架故障',
 unbalance: '不平衡',
 misalignment: '不对中',
 unknown: '未知故障'
 };
 return names[type] || '未知故障';
}
function getConfidenceColor(confidence) {
 if (confidence >= 0.8)
 return '#ff4757';
 if (confidence >= 0.6)
 return '#ffa502';
 return '#2ed573';
}
function getSeverityClass(severity) {
 return severity || 'low';
}
function getSeverityText(severity) {
 return { low: '低', medium: '中', high: '高' }[severity] || '低';
}
function initCharts() {
 if (!envelopeChartRef.value || !signalChartRef.value)
 return;
 envelopeChart = echarts.init(envelopeChartRef.value, 'dark');
 signalChart = echarts.init(signalChartRef.value, 'dark');
 updateCharts();
}
function updateCharts() {
 if (!envelopeChart || !signalChart)
 return;
 const result = store.faultAnalysis.result;
 if (!result)
 return;
 const spectrum = result.envelope_spectrum;
 if (spectrum) {
 const envelopeOption = {
 backgroundColor: 'transparent',
 grid: { left: '10%', right: '5%', top: '15%', bottom: '15%' },
 tooltip: {
 trigger: 'axis',
 formatter: (params) => {
 const p = params[0];
 return `频率: ${p.value[0].toFixed(1)} Hz<br/>幅值: ${p.value[1].toFixed(3)}`;
 }
 },
 xAxis: {
 type: 'category',
 data: spectrum.frequencies?.map((f, i) => i % 10 === 0 ? f.toFixed(0) : '') || [],
 axisLabel: { color: '#888', fontSize: 10 },
 axisLine: { lineStyle: { color: '#333' } }
 },
 yAxis: {
 type: 'value',
 name: '幅值',
 nameTextStyle: { color: '#888', fontSize: 10 },
 axisLabel: { color: '#888', fontSize: 10 },
 splitLine: { lineStyle: { color: '#222' } }
 },
 series: [{
 type: 'line',
 data: spectrum.spectrum?.map((s, i) => [spectrum.frequencies[i], s]) || [],
 smooth: true,
 lineStyle: { width: 1.5, color: '#00d4ff' },
 showSymbol: false,
 areaStyle: {
 color: {
 type: 'linear', x: 0, y: 0, x2: 0, y2: 1,
 colorStops: [
 { offset: 0, color: 'rgba(0, 212, 255, 0.4)' },
 { offset: 1, color: 'rgba(0, 212, 255, 0)' }
 ]
 }
 }
 }]
 };
 envelopeChart.setOption(envelopeOption);
 }
 const envelopeSignal = result.envelope_signal;
 if (envelopeSignal) {
 const downsampled = downsampleSignal(envelopeSignal, 500);
 const signalOption = {
 backgroundColor: 'transparent',
 grid: { left: '10%', right: '5%', top: '15%', bottom: '15%' },
 tooltip: {
 trigger: 'axis',
 formatter: (params) => {
 const p = params[0];
 return `采样点: ${p.dataIndex}<br/>幅值: ${p.value.toFixed(3)}`;
 }
 },
 xAxis: {
 type: 'category',
 data: downsampled.map((_, i) => i),
 axisLabel: { show: false },
 axisLine: { lineStyle: { color: '#333' } }
 },
 yAxis: {
 type: 'value',
 name: '包络幅值',
 nameTextStyle: { color: '#888', fontSize: 10 },
 axisLabel: { color: '#888', fontSize: 10 },
 splitLine: { lineStyle: { color: '#222' } }
 },
 series: [{
 type: 'line',
 data: downsampled,
 smooth: true,
 lineStyle: { width: 1, color: '#ff6b6b' },
 showSymbol: false,
 areaStyle: {
 color: {
 type: 'linear', x: 0, y: 0, x2: 0, y2: 1,
 colorStops: [
 { offset: 0, color: 'rgba(255, 107, 107, 0.3)' },
 { offset: 1, color: 'rgba(255, 107, 107, 0)' }
 ]
 }
 }
 }]
 };
 signalChart.setOption(signalOption);
 }
}
function downsampleSignal(signal, targetPoints) {
 if (signal.length <= targetPoints)
 return signal;
 const result = [];
 const factor = Math.ceil(signal.length / targetPoints);
 for (let i = 0; i < signal.length; i += factor) {
 result.push(signal[i]);
 }
 return result;
}
watch(() => store.faultAnalysis.result, () => {
 if (store.faultAnalysis.result) {
 setTimeout(updateCharts, 100);
 }
});
function handleResize() {
 envelopeChart?.resize();
 signalChart?.resize();
}
onMounted(() => {
 setTimeout(initCharts, 100);
 window.addEventListener('resize', handleResize);
});
onUnmounted(() => {
 envelopeChart?.dispose();
 signalChart?.dispose();
 window.removeEventListener('resize', handleResize);
});
</script>

<style scoped>
.fault-modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.8);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
  backdrop-filter: blur(4px);
}

.fault-modal {
  background: linear-gradient(135deg, #0a0e1a 0%, #1a1f3a 100%);
  border: 1px solid var(--border-color);
  border-radius: 12px;
  width: 90%;
  max-width: 1200px;
  max-height: 90vh;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  box-shadow: 0 0 40px rgba(0, 212, 255, 0.2);
}

.modal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 20px 24px;
  border-bottom: 1px solid var(--border-color);
  background: rgba(0, 212, 255, 0.05);
}

.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.modal-icon {
  font-size: 24px;
}

.modal-header h2 {
  font-size: 20px;
  color: var(--primary-color);
  margin: 0;
}

.device-tag {
  background: rgba(0, 212, 255, 0.2);
  color: var(--primary-color);
  padding: 4px 12px;
  border-radius: 4px;
  font-size: 12px;
  font-family: 'Consolas', monospace;
}

.close-btn {
  width: 32px;
  height: 32px;
  border: none;
  background: rgba(255, 255, 255, 0.1);
  color: var(--text-secondary);
  font-size: 24px;
  border-radius: 4px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s;
}

.close-btn:hover {
  background: var(--danger-color);
  color: white;
}

.modal-body {
  flex: 1;
  overflow-y: auto;
  padding: 24px;
}

.processing-state,
.error-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 60px 20px;
  text-align: center;
}

.spinner {
  width: 60px;
  height: 60px;
  border: 3px solid rgba(0, 212, 255, 0.2);
  border-top-color: var(--primary-color);
  border-radius: 50%;
  animation: spin 1s linear infinite;
  margin-bottom: 20px;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.processing-text {
  font-size: 18px;
  color: var(--primary-color);
  margin-bottom: 16px;
}

.progress-bar {
  width: 300px;
  height: 8px;
  background: rgba(255, 255, 255, 0.1);
  border-radius: 4px;
  overflow: hidden;
  margin-bottom: 8px;
}

.progress-fill {
  height: 100%;
  background: linear-gradient(90deg, var(--primary-color), var(--secondary-color));
  transition: width 0.3s ease;
}

.progress-text {
  font-size: 14px;
  color: var(--text-secondary);
  font-family: 'Consolas', monospace;
}

.error-icon {
  font-size: 48px;
  margin-bottom: 16px;
}

.error-text {
  font-size: 18px;
  color: var(--danger-color);
  margin-bottom: 8px;
}

.error-message {
  font-size: 14px;
  color: var(--text-secondary);
  margin-bottom: 20px;
}

.retry-btn {
  padding: 10px 24px;
  background: var(--primary-color);
  color: var(--bg-dark);
  border: none;
  border-radius: 6px;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
}

.retry-btn:hover {
  background: #00b8e6;
}

.result-summary {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-bottom: 24px;
}

.summary-card {
  background: rgba(0, 0, 0, 0.3);
  border: 1px solid var(--border-color);
  border-radius: 8px;
  padding: 16px;
  text-align: center;
}

.summary-card.severity-high {
  border-color: var(--danger-color);
  background: rgba(255, 71, 87, 0.1);
}

.summary-card.severity-medium {
  border-color: var(--warning-color);
  background: rgba(255, 165, 2, 0.1);
}

.card-label {
  font-size: 12px;
  color: var(--text-secondary);
  margin-bottom: 8px;
}

.card-value {
  font-size: 24px;
  font-weight: 700;
  color: var(--primary-color);
  font-family: 'Consolas', monospace;
}

.card-value.small {
  font-size: 13px;
}

.charts-section {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
  margin-bottom: 24px;
}

.chart-panel {
  background: rgba(0, 0, 0, 0.3);
  border: 1px solid var(--border-color);
  border-radius: 8px;
  padding: 16px;
}

.chart-title {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
}

.chart-title span:first-child {
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
}

.chart-hint {
  font-size: 11px;
  color: var(--text-secondary);
  font-family: 'Consolas', monospace;
}

.chart-small {
  height: 200px;
}

.section-title {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 16px;
  padding-bottom: 8px;
  border-bottom: 1px solid var(--border-color);
}

.feature-count {
  font-size: 12px;
  color: var(--primary-color);
  font-weight: normal;
}

.features-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
  margin-bottom: 24px;
}

.feature-card {
  background: rgba(0, 0, 0, 0.3);
  border: 1px solid var(--border-color);
  border-radius: 6px;
  padding: 12px;
}

.feature-freq {
  font-size: 18px;
  font-weight: 700;
  color: var(--primary-color);
  font-family: 'Consolas', monospace;
  margin-bottom: 4px;
}

.feature-amp {
  font-size: 11px;
  color: var(--text-secondary);
  margin-bottom: 8px;
}

.feature-bar {
  height: 4px;
  background: rgba(255, 255, 255, 0.1);
  border-radius: 2px;
  overflow: hidden;
}

.feature-bar-fill {
  height: 100%;
  background: linear-gradient(90deg, var(--primary-color), var(--secondary-color));
  transition: width 0.3s ease;
}

.fault-diagnosis-section {
  margin-bottom: 24px;
}

.diagnosis-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.diagnosis-item {
  display: flex;
  align-items: center;
  gap: 16px;
  background: rgba(0, 0, 0, 0.3);
  border: 1px solid var(--border-color);
  border-radius: 8px;
  padding: 16px;
}

.diagnosis-icon {
  font-size: 32px;
  width: 48px;
  height: 48px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(255, 255, 255, 0.05);
  border-radius: 8px;
}

.diagnosis-info {
  flex: 1;
}

.diagnosis-type {
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 4px;
}

.diagnosis-detail {
  font-size: 12px;
  color: var(--text-secondary);
}

.confidence-ring svg {
  width: 48px;
  height: 48px;
}

.history-section {
  margin-bottom: 24px;
}

.history-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.history-item {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 12px 16px;
  background: rgba(0, 0, 0, 0.2);
  border-radius: 6px;
  font-size: 12px;
}

.history-time {
  color: var(--text-secondary);
  font-family: 'Consolas', monospace;
  min-width: 180px;
}

.history-severity {
  padding: 2px 8px;
  border-radius: 4px;
  font-weight: 600;
}

.history-severity.high {
  background: rgba(255, 71, 87, 0.2);
  color: var(--danger-color);
}

.history-severity.medium {
  background: rgba(255, 165, 2, 0.2);
  color: var(--warning-color);
}

.history-severity.low {
  background: rgba(46, 213, 115, 0.2);
  color: var(--success-color);
}

.history-faults {
  color: var(--text-secondary);
  margin-left: auto;
}

.modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  padding: 16px 24px;
  border-top: 1px solid var(--border-color);
  background: rgba(0, 0, 0, 0.3);
}

.btn-secondary {
  padding: 10px 24px;
  background: transparent;
  color: var(--text-secondary);
  border: 1px solid var(--border-color);
  border-radius: 6px;
  font-size: 14px;
  cursor: pointer;
  transition: all 0.2s;
}

.btn-secondary:hover {
  background: rgba(255, 255, 255, 0.1);
  color: var(--text-primary);
}

.btn-primary {
  padding: 10px 24px;
  background: var(--primary-color);
  color: var(--bg-dark);
  border: none;
  border-radius: 6px;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
}

.btn-primary:hover {
  background: #00b8e6;
}

.modal-enter-active,
.modal-leave-active {
  transition: all 0.3s ease;
}

.modal-enter-from,
.modal-leave-to {
  opacity: 0;
}

.modal-enter-from .fault-modal,
.modal-leave-to .fault-modal {
  transform: scale(0.95);
  opacity: 0;
}
</style>
