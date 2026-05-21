import numpy as np
from typing import Dict, Any, Tuple

try:
    import fft_ext
    CPP_FFT_AVAILABLE = True
except ImportError:
    CPP_FFT_AVAILABLE = False
    print("Warning: C++ FFT extension not available, using numpy FFT")


class SpectrumAnalyzer:
    def __init__(self):
        self.use_cpp = CPP_FFT_AVAILABLE

    def compute_spectrum(self, signal: np.ndarray, sampling_rate: int) -> Tuple[np.ndarray, np.ndarray]:
        n = len(signal)
        
        if self.use_cpp:
            magnitudes = np.array(fft_ext.fft_magnitude(signal.tolist()))
            freqs = np.array(fft_ext.fft_frequencies(n, sampling_rate))
        else:
            fft_result = np.fft.rfft(signal)
            magnitudes = np.abs(fft_result)
            freqs = np.fft.rfftfreq(n, d=1.0/sampling_rate)
        
        return freqs, magnitudes

    def compute_3axis_spectrum(self, x: np.ndarray, y: np.ndarray, z: np.ndarray, sampling_rate: np.ndarray, sampling_rate_val: int) -> Dict[str, Any]:
        freqs_x, mag_x = self.compute_spectrum(x, sampling_rate_val)
        freqs_y, mag_y = self.compute_spectrum(y, sampling_rate_val)
        freqs_z, mag_z = self.compute_spectrum(z, sampling_rate_val)

        combined_magnitude = np.sqrt(mag_x**2 + mag_y**2 + mag_z**2)

        return {
            'frequencies': freqs_x.tolist(),
            'x_magnitude': mag_x.tolist(),
            'y_magnitude': mag_y.tolist(),
            'z_magnitude': mag_z.tolist(),
            'combined_magnitude': combined_magnitude.tolist(),
            'sampling_rate': sampling_rate_val
        }

    def extract_features(self, magnitudes: np.ndarray, freqs: np.ndarray) -> Dict[str, float]:
        if len(magnitudes) == 0:
            return {}

        peak_idx = np.argmax(magnitudes)
        peak_freq = freqs[peak_idx]
        peak_mag = magnitudes[peak_idx]

        rms = np.sqrt(np.mean(magnitudes**2))
        mean = np.mean(magnitudes)
        std = np.std(magnitudes)
        skewness = np.mean(((magnitudes - mean) / std) ** 3) if std > 0 else 0
        kurtosis = np.mean(((magnitudes - mean) / std) ** 4) if std > 0 else 0
        crest_factor = peak_mag / rms if rms > 0 else 0

        return {
            'peak_frequency': float(peak_freq),
            'peak_magnitude': float(peak_mag),
            'rms': float(rms),
            'mean': float(mean),
            'std': float(std),
            'skewness': float(skewness),
            'kurtosis': float(kurtosis),
            'crest_factor': float(crest_factor)
        }
