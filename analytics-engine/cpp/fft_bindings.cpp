#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include <pybind11/complex.h>
#include "fft.cpp"

namespace py = pybind11;

PYBIND11_MODULE(fft_ext, m) {
    m.doc() = "High-performance FFT module implemented in C++";
    
    m.def("fft_transform", &fft_transform, 
          "Compute FFT of input signal",
          py::arg("input"));
    
    m.def("fft_magnitude", &fft_magnitude,
          "Compute magnitude spectrum of input signal",
          py::arg("input"));
    
    m.def("fft_frequencies", &fft_frequencies,
          "Compute frequency bins for FFT",
          py::arg("n"), py::arg("sampling_rate"));
}
