#include <vector>
#include <complex>
#include <cmath>
#include <algorithm>
#include <numeric>

const double PI = 3.14159265358979323846;

void fft_hilbert(std::vector<std::complex<double>>& a, bool invert) {
    int n = a.size();
    if (n == 1)
        return;

    std::vector<std::complex<double>> a0(n / 2), a1(n / 2);
    for (int i = 0, j = 0; i < n; i += 2, ++j) {
        a0[j] = a[i];
        a1[j] = a[i + 1];
    }

    fft_hilbert(a0, invert);
    fft_hilbert(a1, invert);

    double ang = 2 * PI / n * (invert ? -1 : 1);
    std::complex<double> w(1), wn(cos(ang), sin(ang));
    for (int i = 0; i < n / 2; ++i) {
        a[i] = a0[i] + w * a1[i];
        a[i + n / 2] = a0[i] - w * a1[i];
        if (invert) {
            a[i] /= 2;
            a[i + n / 2] /= 2;
        }
        w *= wn;
    }
}

std::vector<std::complex<double>> hilbert_transform(const std::vector<double>& input) {
    int n = input.size();
    int fft_size = 1;
    while (fft_size < n)
        fft_size <<= 1;

    std::vector<std::complex<double>> fft_data(fft_size, std::complex<double>(0, 0));
    for (int i = 0; i < n; ++i) {
        fft_data[i] = std::complex<double>(input[i], 0);
    }

    fft_hilbert(fft_data, false);

    for (int i = 1; i < fft_size / 2; ++i) {
        fft_data[i] *= 2.0;
    }
    for (int i = fft_size / 2 + 1; i < fft_size; ++i) {
        fft_data[i] = std::complex<double>(0, 0);
    }

    fft_hilbert(fft_data, true);

    std::vector<std::complex<double>> result(n);
    for (int i = 0; i < n; ++i) {
        result[i] = std::complex<double>(input[i], fft_data[i].imag());
    }

    return result;
}

std::vector<double> envelope_detection(const std::vector<double>& input) {
    auto analytic = hilbert_transform(input);
    std::vector<double> envelope(input.size());
    
    for (size_t i = 0; i < input.size(); ++i) {
        envelope[i] = std::abs(analytic[i]);
    }
    
    return envelope;
}

std::vector<double> detrend(const std::vector<double>& input) {
    size_t n = input.size();
    if (n < 2) return input;
    
    double sum_x = 0, sum_y = 0, sum_xy = 0, sum_x2 = 0;
    for (size_t i = 0; i < n; ++i) {
        sum_x += i;
        sum_y += input[i];
        sum_xy += i * input[i];
        sum_x2 += i * i;
    }
    
    double slope = (n * sum_xy - sum_x * sum_y) / (n * sum_x2 - sum_x * sum_x);
    double intercept = (sum_y - slope * sum_x) / n;
    
    std::vector<double> result(n);
    for (size_t i = 0; i < n; ++i) {
        result[i] = input[i] - (intercept + slope * i);
    }
    
    return result;
}

std::vector<double> bandpass_filter(const std::vector<double>& input, 
                                     double low_freq, 
                                     double high_freq, 
                                     double sampling_rate) {
    size_t n = input.size();
    int fft_size = 1;
    while (fft_size < n)
        fft_size <<= 1;

    std::vector<std::complex<double>> fft_data(fft_size, std::complex<double>(0, 0));
    for (size_t i = 0; i < n; ++i) {
        fft_data[i] = std::complex<double>(input[i], 0);
    }

    fft_hilbert(fft_data, false);

    double freq_resolution = sampling_rate / fft_size;
    for (int i = 0; i < fft_size / 2; ++i) {
        double freq = i * freq_resolution;
        if (freq < low_freq || freq > high_freq) {
            fft_data[i] = std::complex<double>(0, 0);
            fft_data[fft_size - i - 1] = std::complex<double>(0, 0);
        }
    }

    fft_hilbert(fft_data, true);

    std::vector<double> result(n);
    for (size_t i = 0; i < n; ++i) {
        result[i] = fft_data[i].real();
    }
    
    return result;
}

struct EnvelopeSpectrumResult {
    std::vector<double> frequencies;
    std::vector<double> envelope_spectrum;
    std::vector<double> envelope_signal;
    std::vector<std::pair<double, double>> fault_features;
};

EnvelopeSpectrumResult envelope_spectrum_analysis(
    const std::vector<double>& input,
    double sampling_rate,
    double low_cutoff = 500.0,
    double high_cutoff = 5000.0,
    int max_fault_features = 10) {
    
    size_t n = input.size();
    
    std::vector<double> filtered = bandpass_filter(input, low_cutoff, high_cutoff, sampling_rate);
    
    std::vector<double> envelope = envelope_detection(filtered);
    
    std::vector<double> envelope_detrended = detrend(envelope);
    
    double mean = std::accumulate(envelope_detrended.begin(), envelope_detrended.end(), 0.0) / n;
    for (auto& val : envelope_detrended) {
        val -= mean;
    }
    
    std::vector<std::complex<double>> fft_env(envelope_detrended.begin(), envelope_detrended.end());
    
    int fft_size = 1;
    while (fft_size < n)
        fft_size <<= 1;
    fft_env.resize(fft_size, std::complex<double>(0, 0));
    
    fft_hilbert(fft_env, false);
    
    std::vector<double> spectrum(fft_size / 2);
    std::vector<double> freqs(fft_size / 2);
    double freq_res = sampling_rate / fft_size;
    
    for (int i = 0; i < fft_size / 2; ++i) {
        spectrum[i] = std::abs(fft_env[i]);
        freqs[i] = i * freq_res;
    }
    
    std::vector<std::pair<double, double>> fault_features;
    std::vector<size_t> peak_indices;
    
    for (size_t i = 3; i < spectrum.size() - 3; ++i) {
        if (spectrum[i] > spectrum[i-1] && spectrum[i] > spectrum[i+1] &&
            spectrum[i] > spectrum[i-2] && spectrum[i] > spectrum[i+2]) {
            
            double threshold = std::accumulate(spectrum.begin(), spectrum.end(), 0.0) / spectrum.size() * 3;
            if (spectrum[i] > threshold) {
                peak_indices.push_back(i);
            }
        }
    }
    
    std::sort(peak_indices.begin(), peak_indices.end(),
              [&spectrum](size_t a, size_t b) { return spectrum[a] > spectrum[b]; });
    
    for (size_t i = 0; i < std::min(peak_indices.size(), (size_t)max_fault_features); ++i) {
        size_t idx = peak_indices[i];
        fault_features.push_back({freqs[idx], spectrum[idx]});
    }
    
    EnvelopeSpectrumResult result;
    result.frequencies = freqs;
    result.envelope_spectrum = spectrum;
    result.envelope_signal = envelope;
    result.fault_features = fault_features;
    
    return result;
}

std::vector<double> compute_rms_sliding_window(const std::vector<double>& input, 
                                               int window_size,
                                               int overlap = 50) {
    size_t n = input.size();
    int step = window_size * (100 - overlap) / 100;
    if (step <= 0) step = 1;
    
    std::vector<double> rms_values;
    
    for (size_t i = 0; i + window_size <= n; i += step) {
        double sum_sq = 0;
        for (size_t j = i; j < i + window_size; ++j) {
            sum_sq += input[j] * input[j];
        }
        rms_values.push_back(std::sqrt(sum_sq / window_size));
    }
    
    return rms_values;
}
