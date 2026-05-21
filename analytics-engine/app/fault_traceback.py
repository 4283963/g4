import numpy as np
import logging
from typing import Dict, Any, List, Optional, Tuple
import time
from datetime import datetime

try:
    import hilbert_ext
    HILBERT_CPP_AVAILABLE = True
except ImportError:
    HILBERT_CPP_AVAILABLE = False
    print("Warning: C++ Hilbert extension not available, using fallback")

try:
    from scipy.signal import hilbert, butter, filtfilt
    SCIPY_AVAILABLE = True
except ImportError:
    SCIPY_AVAILABLE = False

logger = logging.getLogger(__name__)


class FaultTracebackAnalyzer:
    def __init__(self):
        self.use_cpp = HILBERT_CPP_AVAILABLE

    def _hilbert_transform_cpp(self, signal: np.ndarray) -> np.ndarray:
        analytic = hilbert_ext.hilbert_transform(signal.tolist())
        return np.array([complex(c.real, c.imag) for c in analytic])

    def _hilbert_transform_scipy(self, signal: np.ndarray) -> np.ndarray:
        return hilbert(signal)

    def hilbert_transform(self, signal: np.ndarray) -> np.ndarray:
        if self.use_cpp:
            return self._hilbert_transform_cpp(signal)
        elif SCIPY_AVAILABLE:
            return self._hilbert_transform_scipy(signal)
        else:
            raise ImportError("No Hilbert transform implementation available")

    def envelope_detection(self, signal: np.ndarray) -> np.ndarray:
        if self.use_cpp:
            return np.array(hilbert_ext.envelope_detection(signal.tolist()))
        else:
            analytic = self.hilbert_transform(signal)
            return np.abs(analytic)

    def detrend(self, signal: np.ndarray) -> np.ndarray:
        if self.use_cpp:
            return np.array(hilbert_ext.detrend(signal.tolist()))
        else:
            return signal - np.mean(signal)

    def bandpass_filter(self, signal: np.ndarray, low_freq: float, high_freq: float, sampling_rate: float) -> np.ndarray:
        if self.use_cpp:
            return np.array(hilbert_ext.bandpass_filter(
                signal.tolist(), low_freq, high_freq, sampling_rate
            ))
        elif SCIPY_AVAILABLE:
            nyquist = 0.5 * sampling_rate
            low = low_freq / nyquist
            high = high_freq / nyquist
            b, a = butter(4, [low, high], btype='band')
            return filtfilt(b, a, signal)
        else:
            return signal

    def envelope_spectrum_analysis(
        self,
        signal: np.ndarray,
        sampling_rate: float,
        low_cutoff: float = 500.0,
        high_cutoff: float = 5000.0,
        max_fault_features: int = 10
    ) -> Dict[str, Any]:
        if self.use_cpp:
            result = hilbert_ext.envelope_spectrum_analysis(
                signal.tolist(),
                sampling_rate,
                low_cutoff,
                high_cutoff,
                max_fault_features
            )
            return {
                'frequencies': list(result.frequencies),
                'envelope_spectrum': list(result.envelope_spectrum),
                'envelope_signal': list(result.envelope_signal),
                'fault_features': [[float(f), float(a)] for f, a in result.fault_features]
            }
        else:
            filtered = self.bandpass_filter(signal, low_cutoff, high_cutoff, sampling_rate)
            envelope = self.envelope_detection(filtered)
            envelope_detrended = envelope - np.mean(envelope)
            
            n = len(envelope_detrended)
            fft_result = np.fft.rfft(envelope_detrended)
            spectrum = np.abs(fft_result)
            freqs = np.fft.rfftfreq(n, d=1.0/sampling_rate)
            
            fault_features = self._extract_fault_features(freqs, spectrum, max_fault_features)
            
            return {
                'frequencies': freqs.tolist(),
                'envelope_spectrum': spectrum.tolist(),
                'envelope_signal': envelope.tolist(),
                'fault_features': fault_features
            }

    def _extract_fault_features(
        self,
        frequencies: np.ndarray,
        spectrum: np.ndarray,
        max_features: int
    ) -> List[List[float]]:
        peaks = []
        threshold = np.mean(spectrum) * 3
        
        for i in range(3, len(spectrum) - 3):
            if (spectrum[i] > spectrum[i-1] and 
                spectrum[i] > spectrum[i+1] and
                spectrum[i] > spectrum[i-2] and 
                spectrum[i] > spectrum[i+2] and
                spectrum[i] > threshold):
                peaks.append((frequencies[i], spectrum[i]))
        
        peaks.sort(key=lambda x: x[1], reverse=True)
        return [[float(f), float(a)] for f, a in peaks[:max_features]]

    def _identify_fault_type(self, fault_features: List[List[float]], device_info: Dict[str, Any]) -> Dict[str, Any]:
        bpfi = device_info.get('bpfi', None)
        bpfo = device_info.get('bpfo', None)
        bsf = device_info.get('bsf', None)
        ftf = device_info.get('ftf', None)
        
        detected_faults = []
        
        for freq, amplitude in fault_features:
            fault_type = 'unknown'
            confidence = 0.0
            
            if bpfi and abs(freq - bpfi) < 5:
                fault_type = 'inner_race'
                confidence = 0.9
            elif bpfo and abs(freq - bpfo) < 5:
                fault_type = 'outer_race'
                confidence = 0.9
            elif bsf and abs(freq - bsf) < 5:
                fault_type = 'rolling_element'
                confidence = 0.85
            elif ftf and abs(freq - ftf) < 5:
                fault_type = 'cage'
                confidence = 0.8
            elif freq < 50:
                fault_type = 'unbalance'
                confidence = 0.6
            elif 50 <= freq < 200:
                fault_type = 'misalignment'
                confidence = 0.5
            
            if confidence > 0:
                detected_faults.append({
                    'frequency': freq,
                    'amplitude': amplitude,
                    'fault_type': fault_type,
                    'confidence': confidence
                })
        
        return {
            'detected_faults': detected_faults,
            'severity': 'high' if len(detected_faults) > 2 else 'medium' if len(detected_faults) > 0 else 'low'
        }

    def analyze_fault_traceback(
        self,
        device_id: str,
        vibration_history: List[Dict[str, Any]],
        device_info: Optional[Dict[str, Any]] = None,
        duration_minutes: int = 5
    ) -> Dict[str, Any]:
        if not vibration_history:
            return {
                'device_id': device_id,
                'error': 'No vibration data available for analysis',
                'timestamp': time.time()
            }

        logger.info(f"Starting fault traceback analysis for device {device_id}, {len(vibration_history)} samples")

        combined_x = []
        combined_y = []
        combined_z = []
        timestamps = []

        for data in vibration_history:
            combined_x.extend(data.get('x', []))
            combined_y.extend(data.get('y', []))
            combined_z.extend(data.get('z', []))
            timestamps.append(data.get('timestamp', 0))

        if len(combined_x) == 0:
            return {
                'device_id': device_id,
                'error': 'Empty vibration data',
                'timestamp': time.time()
            }

        x_signal = np.array(combined_x, dtype=np.float64)
        y_signal = np.array(combined_y, dtype=np.float64)
        z_signal = np.array(combined_z, dtype=np.float64)
        combined_signal = np.sqrt(x_signal**2 + y_signal**2 + z_signal**2)

        sampling_rate = vibration_history[0].get('sampling_rate', 1000)

        logger.info(f"Signal length: {len(combined_signal)} samples, sampling rate: {sampling_rate} Hz")

        try:
            analysis_result = self.envelope_spectrum_analysis(
                combined_signal,
                sampling_rate,
                low_cutoff=500.0,
                high_cutoff=5000.0,
                max_fault_features=15
            )

            fault_diagnosis = self._identify_fault_type(
                analysis_result['fault_features'],
                device_info or {}
            )

            rms_values = {
                'x': float(np.sqrt(np.mean(x_signal**2))),
                'y': float(np.sqrt(np.mean(y_signal**2))),
                'z': float(np.sqrt(np.mean(z_signal**2))),
                'combined': float(np.sqrt(np.mean(combined_signal**2)))
            }

            peak_values = {
                'x': float(np.max(np.abs(x_signal))),
                'y': float(np.max(np.abs(y_signal))),
                'z': float(np.max(np.abs(z_signal))),
                'combined': float(np.max(np.abs(combined_signal)))
            }

            kurtosis_values = {
                'combined': float(np.mean(((combined_signal - np.mean(combined_signal)) / np.std(combined_signal))**4)) if np.std(combined_signal) > 0 else 0
            }

            result = {
                'device_id': device_id,
                'timestamp': time.time(),
                'analysis_duration_minutes': duration_minutes,
                'samples_analyzed': len(vibration_history),
                'signal_length': len(combined_signal),
                'sampling_rate': sampling_rate,
                'time_range': {
                    'start': min(timestamps) if timestamps else 0,
                    'end': max(timestamps) if timestamps else 0
                },
                'rms_values': rms_values,
                'peak_values': peak_values,
                'kurtosis': kurtosis_values,
                'envelope_spectrum': {
                    'frequencies': analysis_result['frequencies'],
                    'spectrum': analysis_result['envelope_spectrum']
                },
                'envelope_signal': analysis_result['envelope_signal'],
                'fault_features': analysis_result['fault_features'],
                'fault_diagnosis': fault_diagnosis,
                'analysis_complete': True
            }

            logger.info(f"Fault traceback analysis complete for {device_id}, "
                       f"detected {len(fault_diagnosis['detected_faults'])} potential faults")

            return result

        except Exception as e:
            logger.error(f"Error in fault traceback analysis: {e}", exc_info=True)
            return {
                'device_id': device_id,
                'error': f'Analysis failed: {str(e)}',
                'timestamp': time.time()
            }
