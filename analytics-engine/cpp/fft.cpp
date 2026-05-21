#include <vector>
#include <complex>
#include <cmath>

const double PI = 3.14159265358979323846;

void fft(std::vector<std::complex<double>>& a, bool invert) {
    int n = a.size();
    if (n == 1)
        return;

    std::vector<std::complex<double>> a0(n / 2), a1(n / 2);
    for (int i = 0, j = 0; i < n; i += 2, ++j) {
        a0[j] = a[i];
        a1[j] = a[i + 1];
    }

    fft(a0, invert);
    fft(a1, invert);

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

std::vector<std::complex<double>> fft_transform(const std::vector<double>& input) {
    std::vector<std::complex<double>> data(input.begin(), input.end());
    
    int n = 1;
    while (n < data.size())
        n <<= 1;
    data.resize(n, std::complex<double>(0, 0));
    
    fft(data, false);
    return data;
}

std::vector<double> fft_magnitude(const std::vector<double>& input) {
    auto result = fft_transform(input);
    std::vector<double> magnitudes;
    magnitudes.reserve(result.size() / 2);
    
    for (size_t i = 0; i < result.size() / 2; ++i) {
        double mag = std::abs(result[i]);
        magnitudes.push_back(mag);
    }
    
    return magnitudes;
}

std::vector<double> fft_frequencies(int n, double sampling_rate) {
    std::vector<double> freqs;
    double resolution = sampling_rate / n;
    for (int i = 0; i < n / 2; ++i) {
        freqs.push_back(i * resolution);
    }
    return freqs;
}
